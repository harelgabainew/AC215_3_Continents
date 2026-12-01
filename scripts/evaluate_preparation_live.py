"""One declared old/new analysis, with shared durable validation accounting.

Run in the existing local API image. --new-source overlays the candidate Python
sources only in this process. The running application keeps its original code.
The original populated Vertex ledger must be supplied, never a new cost ledger.
"""

import argparse
import hashlib
import json
import os
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic


def save(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["old", "new"], required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--new-source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--budget-ledger", type=Path, required=True)
    parser.add_argument("--resolved-preflight", default="")
    parser.add_argument("--resume-remaining", default="")
    parser.add_argument("--allow-approved-batch", action="store_true")
    args = parser.parse_args()
    if (
        not args.allow_approved_batch
        or os.getenv("K_SERVICE")
        or os.getenv("FUNCTION_TARGET")
    ):
        parser.error("Explicit approved local batch required")
    if args.mode == "new":
        if not args.new_source:
            parser.error("New source directory is required")
        sys.path[:0] = [
            str(args.new_source / p)
            for p in ("services/api/src", "ml/src", "packages/contracts/src", ".")
        ]

    from discussion_validation_budget import BudgetedGenerator, ValidationBudget
    from preparation_validation_control import KEY, ValidationControl

    from antagonist_api.discussion.generation import GenerationClient
    from antagonist_api.errors import DependencyUnavailable
    from antagonist_api.extraction.jev_client import JevClient
    from antagonist_api.jobs.settings import DiscussionSettings
    from antagonist_api.jobs.storage import SQLiteDocuments
    from antagonist_api.observations import ObservationClient, fred_vintage
    from antagonist_api.orchestration.argument_pipeline import ArgumentPipeline
    from antagonist_api.orchestration.verification_context import VerificationContext
    from antagonist_api.retrieval import SeriesRetriever
    from antagonist_ml.catalog import CATALOG
    from antagonist_ml.inference.check_periods import required_observations
    from antagonist_ml.inference.time_resolution import time_context

    settings = DiscussionSettings.from_env()
    if (
        settings.store != "sqlite"
        or not settings.development_uid
        or not Path(settings.sqlite_path).is_file()
    ):
        parser.error("Must retain the existing local development admission store")
    ledger = ValidationBudget(args.budget_ledger, require_existing=True)
    control = ValidationControl(SQLiteDocuments(settings.sqlite_path))
    batch = control.authorize(
        input_hash=hashlib.sha256(args.inputs.read_bytes()).hexdigest(),
        approval="Harel approved the bounded Phase 3 live batch",
        max_daily_jobs=settings.max_daily_jobs,
    )
    case = next(c for c in json.loads(args.inputs.read_bytes()) if c["id"] == args.case)
    if case["context"]:
        parser.error("This comparison is frozen to context-free inputs")
    folder = args.output / (
        args.case + "-" + args.mode + ("-resumed" if args.resolved_preflight else "")
    )
    folder.mkdir(parents=True, exist_ok=False)
    if args.resolved_preflight:
        control.resolve_unbilled_preflight(
            args.case, args.mode, args.resolved_preflight
        )
    if args.resume_remaining:
        control.resume_remaining(args.resume_remaining)
    control.start(args.case, args.mode)
    start, deadline = monotonic(), monotonic() + 300
    vintage = fred_vintage(datetime.fromisoformat(batch["started_at"]))
    source = case["source"]["text"]
    save(folder / "input.json", case)
    save(
        folder / "manifest.json",
        {
            "mode": args.mode,
            "source_file": __file__,
            "python_sources": {
                "pipeline": sys.modules[ArgumentPipeline.__module__].__file__,
                "retrieval": sys.modules[SeriesRetriever.__module__].__file__,
            },
            "catalog": CATALOG["fingerprint"],
            "vintage": vintage,
            "batch_id": KEY,
            "independent_acceptance": False,
            "evidence_class": "fresh local providers",
        },
    )

    class Provider:
        def __init__(self):
            self.n = 0

        @contextmanager
        def session(self):
            with JevClient().session() as call:

                def recorded(payload, stage):
                    self.n += 1
                    path = folder / f"jev-{self.n:03d}.json"
                    save(path, {"stage": stage, "request": payload})
                    result = call(
                        payload,
                        stage,
                        deadline=deadline,
                        cancel_event=control.cancel_event,
                    )
                    save(path, {"stage": stage, "request": payload, "response": result})
                    return result

                yield recorded

    class Retriever:
        def __init__(self):
            self.n = 0

        def retrieve(self, text, top_k=10):
            self.n += 1
            client = SeriesRetriever(
                base_url="http://phase3-rag:8001" if args.mode == "new" else None,
                deadline=deadline,
                cancel_event=control.cancel_event,
            )
            rows = client.retrieve(text, top_k=top_k)
            save(
                folder / f"retrieval-{self.n:02d}.json",
                {
                    "query": text,
                    "candidates": [c.model_dump(mode="json") for c in rows],
                },
            )
            return rows

    class Observations:
        def __init__(self):
            self.n = 0
            self.client = ObservationClient(
                vintage=vintage,
                deadline=deadline,
                max_requests=32,
                cancel_event=control.cancel_event,
                before_request=lambda: control.charge("fred_requests", 1),
            )

        def observations(self, claim):
            self.n += 1
            info = {
                "claim": claim.model_dump(mode="json"),
                "required": required_observations(
                    claim.verification_check, CATALOG["series"]
                ),
            }
            save(folder / f"fred-{self.n:02d}.json", info)
            rows = self.client.observations(claim)
            save(
                folder / f"fred-{self.n:02d}.json",
                {**info, "observations": [r.model_dump(mode="json") for r in rows]},
            )
            return rows

    class Generator:
        def __init__(self):
            self.n = 0
            self.client = BudgetedGenerator(GenerationClient.from_env(), ledger)

        def generate(self, messages, schema, control):
            self.n += 1
            path = folder / f"generation-{self.n:02d}.json"
            save(path, {"messages": messages, "schema": schema})
            result, usage = self.client.generate(
                messages,
                schema,
                control,
                diagnostic_observer=lambda d: save(
                    folder / f"generation-diagnostic-{self.n:02d}.json", d
                ),
            )
            save(
                path,
                {
                    "messages": messages,
                    "schema": schema,
                    "response": result,
                    "usage": usage,
                },
            )
            return result, usage

    status, halt = "completed", False
    try:
        observations = Observations()
        if args.mode == "old":
            now = datetime.now(UTC)
            context = time_context(case["reference_date"], case["time_zone"], now)
            job = {
                "id": KEY,
                "input_revision": batch["input_hash"],
                "time_context": context.model_dump(mode="json"),
                "deadline_at": control.deadline_at,
            }
            execution = VerificationContext(job, args.case, control)
            result = ArgumentPipeline(
                retriever=Retriever(), observations=observations, provider=Provider()
            ).analyze(source, execution_context=execution)
            save(folder / "result.json", result.model_dump(mode="json"))
        else:
            from antagonist_api.orchestration.preparation import (
                PreparationEngine,
                verify_prepared,
            )

            request = {
                k: case[k] for k in ("source", "reference_date", "time_zone", "context")
            }
            result = PreparationEngine(
                control=control,
                enabled=True,
                retriever=Retriever(),
                jev=Provider(),
                generator=Generator(),
            ).prepare(request)
            save(folder / "result.json", result.model_dump(mode="json"))
            if result.status in {"ready", "partial_ready"}:
                facts = verify_prepared(result, observations, control)
                save(
                    folder / "facts.json",
                    {key: fact.model_dump(mode="json") for key, fact in facts.items()},
                )
            halt = any(
                i.kind in {"provider_unavailable", "budget_exhausted"}
                for i in result.issues
            )
            if halt:
                status = "provider_or_budget_stopped"
    except Exception as error:
        # No authentication headers, URLs with credentials or full provider bodies.
        status = "analysis_error"
        save(
            folder / "error.json",
            {"type": type(error).__name__, "message": str(error)[:1000]},
        )
        halt = not (
            isinstance(error, DependencyUnavailable)
            and "extracted argument structure" in str(error)
        )
    finally:
        control.finish_run(status, halt=halt)
        save(
            folder / "timing.json",
            {"elapsed_seconds": monotonic() - start, "status": status, "halted": halt},
        )
        save(args.output / "admission-after.json", control.documents.read("admission"))
        save(args.output / "validation-accounting.json", control.documents.read(KEY))
        save(args.output / "vertex-budget.json", ledger.report())
    print(
        json.dumps(
            {"case": args.case, "mode": args.mode, "status": status, "halted": halt}
        ),
        flush=True,
    )
    if halt:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
