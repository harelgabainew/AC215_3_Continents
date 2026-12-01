"""Approved local HTTP -> durable worker -> real providers validation. No tuning."""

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
    args = argparse.ArgumentParser()
    args.add_argument("--source", type=Path, required=True)
    args.add_argument("--output", type=Path, required=True)
    args.add_argument("--budget-ledger", type=Path, required=True)
    args.add_argument("--approved", action="store_true")
    args.add_argument("--resume-unstarted", action="store_true")
    args.add_argument("--verify-fixes", action="store_true")
    args.add_argument("--verify-range-fix", action="store_true")
    args.add_argument("--verify-catalog-fix", action="store_true")
    opts = args.parse_args()
    if not opts.approved or os.getenv("K_SERVICE"):
        raise SystemExit("Explicit local integrated batch approval required")
    sys.path[:0] = [
        str(opts.source / p)
        for p in (
            "services/api/src",
            "ml/src",
            "packages/contracts/src",
            "scripts",
            ".",
        )
    ]
    from discussion_validation_budget import BudgetedGenerator, ValidationBudget
    from fastapi.testclient import TestClient
    from preparation_integrated_budget import APPROVAL, KEY, IntegratedBudget

    from antagonist_api.discussion.generation import GenerationClient
    from antagonist_api.extraction.jev_client import JevClient
    from antagonist_api.jobs.settings import DiscussionSettings
    from antagonist_api.jobs.storage import SQLiteDocuments
    from antagonist_api.main import create_app
    from antagonist_api.observations import ObservationClient
    from antagonist_api.orchestration.preparation import PreparationEngine
    from antagonist_api.preparation.repository import PreparationRepository
    from antagonist_api.preparation.runtime import PreparationWorker, configuration
    from antagonist_api.retrieval import SeriesRetriever
    from antagonist_ml.catalog import CATALOG
    from antagonist_ml.inference.check_periods import required_observations

    settings = DiscussionSettings.from_env()
    if (
        settings.store != "sqlite"
        or not Path(settings.sqlite_path).is_file()
        or not settings.development_uid
    ):
        raise SystemExit("Existing local owner and admission DB are required")
    documents = SQLiteDocuments(settings.sqlite_path)
    ledger = ValidationBudget(opts.budget_ledger, require_existing=True)
    fixtures = opts.source / "tests/fixtures/preparation-evaluation-v1"
    development = {
        c["id"]: c
        for c in json.loads((fixtures / "development-inputs.json").read_text())
    }
    cases = [
        development[k]
        for k in (
            "control-headline",
            "official-002-raw",
            "control-compound-level",
            "control-false-level",
        )
    ]
    cases += [
        dict(
            id="control-revision",
            source=dict(
                id="claim",
                text="The January 2024 unemployment rate was revised down by 0.1 percentage point in the February release.",
            ),
            reference_date="2026-11-30",
            time_zone="UTC",
            context=[],
        )
    ]
    cases += json.loads((fixtures / "reserved-inputs.json").read_text())
    fingerprint = hashlib.sha256(
        (configuration() + json.dumps(cases, sort_keys=True)).encode()
    ).hexdigest()
    if opts.verify_fixes:
        IntegratedBudget.adopt_fixed_candidate(
            documents, datetime.now(UTC), fingerprint
        )
    policy = IntegratedBudget.authorize(
        documents, datetime.now(UTC), approval=APPROVAL, fingerprint=fingerprint
    )
    repo = PreparationRepository(
        documents, configuration=configuration(), budget_policy=policy
    )
    api = TestClient(
        create_app(
            preparation_repository=repo,
            preparation_enabled=True,
            discussion_settings=settings,
        )
    )
    opts.output.mkdir(parents=True, exist_ok=True)
    save(
        opts.output / "manifest.json",
        dict(
            fingerprint=fingerprint,
            catalog=CATALOG["fingerprint"],
            cases=cases,
            evidence_class="fresh local providers through actual HTTP routes and worker; simulated answers",
            baseline="Fresh original-image compound and false-claim baselines are recorded separately under legacy-baselines",
        ),
    )
    if not (opts.output / "admission-before.json").exists():
        save(opts.output / "admission-before.json", documents.read("admission"))
    summary = (
        json.loads((opts.output / "summary.json").read_text())
        if opts.resume_unstarted
        else []
    )
    if opts.resume_unstarted:
        save(
            opts.output / ("operator-continuation-" + datetime.now(UTC).strftime("%H%M%S") + ".json"),
            dict(
                at=datetime.now(UTC).isoformat(),
                reason="Continue unstarted declared cases and explicitly requested corrected development retries in the same sessions. Prior attempts are retained; no allowance, expiry or counter reset.",
                runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            ),
        )

    def run_case(case):
        folder = opts.output / case["id"]
        retry_fixed = opts.verify_fixes and case["id"] in {
            "control-headline",
            "official-002-raw",
            "control-compound-level",
        }
        if retry_fixed:
            folder = folder / "after-fix"
            if opts.verify_range_fix and case["id"] == "control-headline":
                folder = folder.parent / "after-range-fix"
            if opts.verify_catalog_fix and case["id"] == "control-headline":
                folder = folder.parent / "after-catalog-fix"
        if folder.exists():
            if opts.resume_unstarted and (folder / "timing.json").exists():
                return
            raise SystemExit(
                "A case already started. No implicit retry or duplicate evaluation."
            )
        folder.mkdir(parents=True)
        started = monotonic()
        counts = dict(jev=0, retrieval=0, generation=0, fred=0)

        class Provider:
            def __init__(self, control):
                self.control = control

            @contextmanager
            def session(self):
                with JevClient().session() as call:

                    def recorded(payload, stage):
                        counts["jev"] += 1
                        path = folder / f"jev-{counts['jev']:03}.json"
                        save(path, dict(stage=stage, request=payload))
                        result = call(
                            payload,
                            stage,
                            deadline=monotonic() + 290,
                            cancel_event=self.control.cancel_event,
                        )
                        save(path, dict(stage=stage, request=payload, response=result))
                        return result

                    yield recorded

        class Retriever:
            def retrieve(self, text, top_k=10):
                counts["retrieval"] += 1
                rows = SeriesRetriever(
                    base_url="http://phase3-rag:8001", deadline=monotonic() + 290
                ).retrieve(text, top_k=top_k)
                save(
                    folder / f"retrieval-{counts['retrieval']:02}.json",
                    dict(
                        query=text, candidates=[r.model_dump(mode="json") for r in rows]
                    ),
                )
                return rows

        class Generator:
            def generate(self, messages, schema, control):
                counts["generation"] += 1
                path = folder / f"generation-{counts['generation']:02}.json"
                save(path, dict(messages=messages, schema=schema))
                try:
                    result, usage = BudgetedGenerator(
                        GenerationClient.from_env(), ledger
                    ).generate(
                        messages,
                        schema,
                        control,
                        diagnostic_observer=lambda d: save(
                            folder
                            / f"generation-diagnostic-{counts['generation']:02}.json",
                            d,
                        ),
                    )
                except Exception as error:
                    save(
                        folder / f"generation-error-{counts['generation']:02}.json",
                        dict(type=type(error).__name__, code=str(error)[:200]),
                    )
                    raise
                save(
                    path,
                    dict(
                        messages=messages, schema=schema, response=result, usage=usage
                    ),
                )
                return result, usage

        class Observations:
            def __init__(self, control, acquisition):
                self.client = ObservationClient(
                    vintage=acquisition["vintage"],
                    deadline=monotonic() + 290,
                    max_requests=80,
                    cancel_event=control.cancel_event,
                    before_request=lambda: control.charge("fred_requests", 1),
                )

            def observations(self, claim):
                counts["fred"] += 1
                path = folder / f"fred-{counts['fred']:02}.json"
                value = dict(
                    claim=claim.model_dump(mode="json"),
                    required=required_observations(
                        claim.verification_check, CATALOG["series"]
                    ),
                )
                save(path, value)
                result = self.client.observations(claim)
                save(
                    path,
                    {
                        **value,
                        "observations": [r.model_dump(mode="json") for r in result],
                    },
                )
                return result

        worker = PreparationWorker(
            repo,
            engine_factory=lambda control: PreparationEngine(
                control=control,
                enabled=True,
                generator=Generator(),
                jev=Provider(control),
                retriever=Retriever(),
            ),
            observations_factory=Observations,
        )
        request = {
            k: case[k] for k in ("source", "reference_date", "time_zone", "context")
        }
        response = api.post(
            "/api/v1/preparations",
            json=request,
            headers={"Idempotency-Key": "integrated-b-" + case["id"]},
        )
        if response.status_code != 202:
            save(folder / "admission-error.json", response.json())
            raise SystemExit("Admission failed; no provider work started")
        sid = response.json()["id"]
        if retry_fixed:
            retry_response = api.post(
                f"/api/v1/preparations/{sid}/retry",
                json={"expected_revision": response.json()["revision"]},
                headers={
                    "Idempotency-Key": "operator-verify-catalog-fix"
                    if opts.verify_catalog_fix and case["id"] == "control-headline"
                    else "operator-verify-range-fix"
                    if opts.verify_range_fix and case["id"] == "control-headline"
                    else "operator-verify-deterministic-fixes"
                },
            )
            if retry_response.status_code != 202:
                save(folder / "retry-error.json", retry_response.json())
                raise SystemExit("Explicit corrected-candidate retry rejected")

        def current(label):
            value = api.get(f"/api/v1/preparations/{sid}").json()
            save(folder / (label + ".json"), value)
            return value

        def execute(value, label):
            if value["status"] in {"ready", "partial_ready"}:
                r = api.post(
                    f"/api/v1/preparations/{sid}/execute",
                    json={
                        "expected_revision": value["revision"],
                        "allow_partial": True,
                    },
                )
                if r.status_code != 202:
                    raise RuntimeError("Execution admission failed")
                worker.run(sid, settings.development_uid)
            return current(label)

        worker.run(sid, settings.development_uid)
        value = current("prepared-0")
        value = execute(value, "evidence-0")
        answers = {
            "control-headline": "Use US CPI-U all items, not seasonally adjusted (CPIAUCNS). The observation is September 2024. Compare its year-over-year inflation rate with every month from May 2024 through September 2024 inclusive; ties count as highest. The original 3.8% assertion remains unchanged.",
            "official-002-raw": "The observation is February 2024. The monthly change compares January 2024 with February 2024.",
            "control-revision": "I don't know",
        }
        questions = (value.get("preparation") or {}).get("questions", [])
        if questions and case["id"] in answers:
            answer = dict(
                preparation_id=sid,
                expected_revision=value["revision"],
                question_id=questions[0]["id"],
                text=answers[case["id"]],
                unknown=case["id"] == "control-revision",
            )
            save(folder / "simulated-answer.json", answer)
            r = api.post(
                f"/api/v1/preparations/{sid}/answers",
                json=answer,
                headers={"Idempotency-Key": "integrated-answer-" + case["id"]},
            )
            if r.status_code != 202:
                raise RuntimeError("Answer admission failed")
            worker.run(sid, settings.development_uid)
            value = current("prepared-1")
            value = execute(value, "evidence-1")
        row = dict(
            case=case["id"],
            round="corrected-candidate" if retry_fixed else "first-run",
            id=sid,
            status=value["status"],
            elapsed_seconds=monotonic() - started,
            usage=value["usage"],
            error=value["error"],
            counts=counts,
        )
        summary.append(row)
        save(folder / "timing.json", row)
        save(opts.output / "summary.json", summary)
        save(opts.output / "vertex-budget.json", ledger.report())
        save(opts.output / "admission-after.json", documents.read("admission"))
        print(json.dumps(row), flush=True)
        issues = (value.get("preparation") or {}).get("issues", [])
        if value["error"] or any(
            i["kind"] in {"budget_exhausted", "provider_unavailable"} for i in issues
        ):
            raise SystemExit(
                "Provider/budget stopped. Preserve reservations; no automatic retry."
            )

    for case in cases:
        run_case(case)
    save(opts.output / "validation-allowance.json", documents.read("admission")[KEY])


if __name__ == "__main__":
    main()
