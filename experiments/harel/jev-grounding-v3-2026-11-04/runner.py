"""Bounded live experiment runner. Gold references never enter adapter requests."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import importlib
import json
import logging
from pathlib import Path
import threading
from time import perf_counter, sleep

from dotenv import dotenv_values
from typesafe_sdk import TypeSafeClient, RetryPolicy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = "jev-1.14.0"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def write_new(path, value, key=None):
    content = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if key and key in content:
        raise ValueError("Credential detected; refusing to persist output")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", required=True, choices=["atomic", "semantic"])
    parser.add_argument("--cases", required=True, type=Path)
    parser.add_argument("--retrieval", type=Path)
    parser.add_argument("--fixed-context", type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 5))
    parser.add_argument("--extraction", choices=["literal", "model"], default="model")
    parser.add_argument("--reference-date", default="2026-10-18")
    parser.add_argument("--time-zone", default="UTC")
    parser.add_argument("--arm", choices=["literals", "calculation", "precision", "series"], default="literals")
    parser.add_argument('--sequential', action='store_true')
    args = parser.parse_args()
    import settings
    settings.ARM = args.arm
    settings.SEQUENTIAL = args.sequential
    if args.directory.exists():
        parser.error("Run directory already exists; choose an unused immutable destination")
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    if isinstance(cases, dict):
        cases = cases["cases"]
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Duplicate case IDs")
    if args.retrieval:
        retrieved = json.loads(args.retrieval.read_text(encoding="utf-8"))
        contexts = {row["id"]: row for row in retrieved["results"]}
        if any(c["id"] not in contexts or contexts[c["id"]].get("text", contexts[c["id"]].get("query")) != c["text"] for c in cases):
            raise ValueError("Retrieval context differs from evaluation input")
        retrieval_failed = {c["id"] for c in cases if contexts[c["id"]].get("status") == "error"}
        contexts = {c["id"]: contexts[c["id"]].get("candidate_context", []) for c in cases}
    elif args.fixed_context:
        fixed = json.loads(args.fixed_context.read_text(encoding="utf-8"))["candidate_context"]
        contexts = {c["id"]: fixed for c in cases}
        retrieval_failed = set()
    else:
        parser.error("Supply actual retrieval or explicitly labeled fixed context")
    module = importlib.import_module(args.adapter)
    requests = []
    for c in cases:
        if args.adapter == "atomic":
            request = module.build_request(c["text"], contexts[c["id"]])
        else:
            request = module.build_request(c["text"], contexts[c["id"]],
                reference_date=c.get("reference_date", args.reference_date),
                time_zone=c.get("time_zone", args.time_zone), extraction_mode=args.extraction)
        if set(request) != {"state", "questions"}:
            raise ValueError("Adapter returned fields beyond state/questions")
        requests.append(request)
    key = (dotenv_values(ROOT / ".env").get("JEV_API_KEY") or "").strip()
    if not key:
        raise ValueError("JEV_API_KEY is missing")
    for name in ("httpx", "httpx2", "typesafe_sdk"):
        logging.getLogger(name).setLevel(logging.WARNING)
    args.directory.mkdir(parents=True, exist_ok=False)
    source_hashes = {}
    for source in sorted(HERE.glob("*.py")):
        data = source.read_bytes().replace(b"\r\n", b"\n")
        source_hashes[source.name] = hashlib.sha256(data).hexdigest()
        target = args.directory / "source" / source.name
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
    frozen = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(), "model": MODEL,
        "sdk": "typesafe-sdk==0.7.5", "adapter": args.adapter,
        "adapter_version": module.VERSION, "arm": args.arm, "extraction": args.extraction,
        "source_lf_sha256": source_hashes, "cases_semantic_sha256": digest(cases),
        "candidate_context_sha256": digest(contexts), "request_sha256": [digest(r) for r in requests],
        "retrieval_file": str(args.retrieval) if args.retrieval else None,
        "fixed_context_file": str(args.fixed_context) if args.fixed_context else None,
        "workers": args.workers, "timeout_seconds": 30, "automatic_retries": 0,
        "sequential":args.sequential,
    }
    write_new(args.directory / "protocol.json", frozen, key)
    write_new(args.directory / "requests.json", requests, key)
    write_new(args.directory / "cases.json", cases, key)
    write_new(args.directory / "contexts.json", contexts, key)
    results = [None] * len(cases)
    stop = threading.Event()
    output_lock = threading.Lock()

    def work(indexes):
        with TypeSafeClient(api_key=key, base_url="https://api.typesafe.ai", model=MODEL,
                            timeout=30.0, retry=RetryPolicy(max_retries=0)) as client:
            for i in indexes:
                if cases[i]["id"] in retrieval_failed:
                    row = {"status": "error", "prediction": None, "reason": "Upstream retrieval failed", "latency_ms": None}
                elif stop.is_set():
                    row = {"status": "not_attempted", "prediction": None,
                           "reason": "Stopped after fatal provider status", "latency_ms": None}
                else:
                    begin = perf_counter()
                    payload = None
                    try:
                        stages=[]
                        if args.sequential:
                            original=requests[i]
                            first_keys={'scope','metric0','metric1','period_count'} | {k for k in original['questions'] if k.startswith('extract_')}
                            first={'state':original['state'],'questions':{k:v for k,v in original['questions'].items() if k in first_keys}}
                            first_response=client.system_one(**first).model_dump(mode='json')
                            stages.append({'request':first,'response':first_response})
                            resolved={k:{'choice':v['choice'],'selected_option':first['questions'][k]['criteria'][v['choice']],
                                         'probability':v['probabilities'][v['choice']]} for k,v in first_response['answers'].items()}
                            second={'state':{**original['state'],'resolved_source_selections':resolved},
                                    'questions':{k:v for k,v in original['questions'].items() if k not in first_keys}}
                            second_response=client.system_one(**second).model_dump(mode='json')
                            stages.append({'request':second,'response':second_response})
                            if any(s['response'].get('model')!=MODEL for s in stages):raise ValueError('Unexpected stage model')
                            payload={'model':MODEL,'answers':{**first_response['answers'],**second_response['answers']},
                                     'usage':{k:sum((s['response'].get('usage') or {}).get(k,0) for s in stages) for k in ('input_tokens','output_tokens')},
                                     'response_origin':'Locally merged disjoint answers from two recorded sequential provider responses'}
                        else:
                            payload = client.system_one(**requests[i]).model_dump(mode="json")
                        elapsed = (perf_counter() - begin) * 1000
                        if payload.get("model") != MODEL:
                            row = {"status": "invalid_response", "prediction": None, "reason": "Unexpected returned model"}
                        else:
                            row = module.interpret_response(payload, requests[i])
                        row.update(response=payload, latency_ms=elapsed)
                        if stages:row['stages']=stages
                    except Exception as error:
                        code = getattr(error, "status", getattr(error, "status_code", None))
                        row = {"status": "error", "prediction": None, "reason": type(error).__name__,
                               "http_status": code, "latency_ms": (perf_counter() - begin) * 1000}
                        if payload is not None:
                            row["response"] = payload
                        if stages:row['stages']=stages
                        if code in {400, 401, 402, 403, 422, 429}:
                            stop.set()
                    sleep(0.10)
                results[i] = {"id": cases[i]["id"], **row}
                write_new(args.directory / "responses" / f"{i:05d}.json", results[i], key)
                with output_lock:
                    completed = sum(r is not None for r in results)
                    if completed % 10 == 0 or completed == len(cases) or row["status"] == "error":
                        print(json.dumps({"completed": completed, "total": len(cases), "last_status": row["status"]}), flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(work, range(worker, len(cases), args.workers)) for worker in range(args.workers)]
        for future in futures:
            future.result()
    report = {"protocol": frozen, "finished_at_utc": datetime.now(timezone.utc).isoformat(),
              "cases": [{**c, "result": r} for c, r in zip(cases, results)]}
    write_new(args.directory / "results.json", report, key)
    print(json.dumps({"saved": str(args.directory / "results.json"), "cases": len(cases),
                      "statuses": {status: sum(r["status"] == status for r in results) for status in sorted({r["status"] for r in results})}}))


if __name__ == "__main__":
    main()
