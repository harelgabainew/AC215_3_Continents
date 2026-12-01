"""Bounded local Phase 6 Jev/FRED checks; no cloud deployment or automatic retries."""

import argparse
import json
import os
import sys
from pathlib import Path
from time import monotonic


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument(
        "--case",
        choices=[
            "claim-pce",
            "claim-joint",
            "discussion-equivalent",
            "discussion-failed",
            "reranker-off",
            "reranker-active",
        ],
        required=True,
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()
    if not args.allow_live or os.getenv("K_SERVICE"):
        parser.error("Explicit local validation required")
    args.output.mkdir(parents=True, exist_ok=True)
    run_id = args.run_id or args.case
    if not run_id.replace("-", "").isalnum():
        parser.error("Use an alphanumeric run ID")
    output = args.output / (run_id + ".json")
    calls_path = args.output / "jev-calls.json"
    if len(list(args.output.glob("*-session.json"))) >= 6:
        raise ValueError("Phase 6 six-session batch exhausted")
    if output.exists():
        raise ValueError("Retain existing outcome; do not silently repeat a paid case")
    calls = json.loads(calls_path.read_text()) if calls_path.exists() else []
    (args.output / (run_id + "-session.json")).write_text(json.dumps({"case": args.case, "run_id": run_id}))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from antagonist_api.extraction.jev_client import JevSession
    from antagonist_api.orchestration.argument_pipeline import ArgumentPipeline

    original = JevSession.__call__

    def tracked(self, request, stage, **kwargs):
        if len(calls) >= 192:
            raise ValueError("Phase 6 Jev call ceiling reached")
        start = monotonic()
        row = dict(case=run_id, stage=stage, status="attempted")
        calls.append(row)
        calls_path.write_text(json.dumps(calls, indent=2))
        try:
            result = original(self, request, stage, **kwargs)
            row.update(status="completed", usage=result.get("usage", {}))
            return result
        finally:
            row["duration_ms"] = round((monotonic() - start) * 1000, 2)
            calls_path.write_text(json.dumps(calls, indent=2))

    JevSession.__call__ = tracked
    text = "Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020."
    joint = "Personal consumption expenditures fell from March 2020 to April 2020 and the unemployment rate increased from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020."
    pipeline = ArgumentPipeline()
    start = monotonic()
    if args.case.startswith("reranker"):
        from antagonist_api.catalog import CATALOG
        from antagonist_contracts import SeriesCandidate

        parent = args.output.parent
        baseline = next(
            c
            for c in json.loads((parent / "reranker-candidates.json").read_text())
            if c["id"] == "gdp-real"
        )
        measured = next(
            c
            for c in json.loads((parent / "reranker-measurements.json").read_text())[
                "cases"
            ]
            if c["id"] == "gdp-real"
        )
        rows = (
            baseline["records"]
            if args.case == "reranker-off"
            else measured["modes"]["active"]["records"]
        )

        class FrozenRetrieval:
            def retrieve(self, query, top_k=5):
                return [
                    SeriesCandidate(
                        series_id=row["id"],
                        chunk_id=row["chunk_id"],
                        score=row["distance"],
                        score_type="Recorded cosine distance; frozen Phase 6 pool",
                        embedding_revision=row["embedding_revision"],
                        source_url=CATALOG["series"][row["id"]]["source_url"],
                        provider=CATALOG["series"][row["id"]]["provider"],
                        **{
                            k: row["metadata"][k]
                            for k in (
                                "title",
                                "units",
                                "frequency",
                                "seasonal_adjustment",
                            )
                        },
                    )
                    for row in rows[:top_k]
                ]

        pipeline.retriever = FrozenRetrieval()
        value = pipeline.analyze(
            baseline["query"], reference_date="2026-12-01"
        ).model_dump(mode="json")
    elif args.case.startswith("claim"):
        value = pipeline.analyze(
            joint if args.case == "claim-joint" else text, reference_date="2026-12-01"
        ).model_dump(mode="json")
    else:
        from datetime import UTC, datetime, timedelta
        from uuid import uuid4

        from antagonist_api.discussion.engine import DiscussionEngine
        from antagonist_api.discussion.generation import messages_for
        from antagonist_contracts import TimeContext
        from antagonist_contracts.discussion import DiscussionRequest

        class Control:
            def check(self):
                if monotonic() - start > 600:
                    raise ValueError("Session deadline exceeded")

            def charge(self, *args):
                self.check()

            def begin_call(self, *args):
                self.check()
                return str(uuid4())

            def finish_call(self, *args):
                self.check()

        false = "Personal consumption expenditures increased from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020."
        request = DiscussionRequest(
            schema_version="discussion-2.0",
            evidence_first=True,
            main_post=dict(id="post", author="Post author", text=text),
            comments=[
                dict(
                    id="a",
                    author="Participant A",
                    text=false if args.case == "discussion-failed" else text,
                ),
                dict(id="b", author="Participant B", text=joint),
                dict(id="c", author="Participant C", text=false),
                dict(
                    id="d",
                    author="Participant D",
                    text="Protecting jobs should be the priority, even when people disagree.",
                ),
            ],
            reference_date="2026-12-01",
            focus=dict(text=text, source_id="post", kind="descriptive"),
        )
        job = dict(
            id="phase6-" + args.case,
            input_revision=0,
            request=request.model_dump(mode="json"),
            time_context=TimeContext(
                analyzed_at=datetime.now(UTC),
                reference_date="2026-12-01",
                time_zone="UTC",
                reference_source="user_supplied",
            ).model_dump(mode="json"),
            deadline_at=(datetime.now(UTC) + timedelta(minutes=10)).isoformat(),
            checkpoints={},
        )
        engine = DiscussionEngine(pipeline=pipeline)
        control = Control()
        for source in request.sources:
            for prefix in ("classify", "verify"):
                stage = prefix + ":" + source.id
                job["checkpoints"][stage] = engine.run_stage(job, stage, control)
                output.with_suffix(".partial.json").write_text(
                    json.dumps(job, indent=2)
                )
        value = engine.run_stage(job, "assemble", control)
        from antagonist_contracts.discussion import DiscussionResult

        record = DiscussionResult.model_validate(value)
        (args.output / (run_id + "-agent-packets.json")).write_text(
            json.dumps(
                {
                    role: messages_for(record, role)
                    for role in ("support", "oppose", "arbiter")
                },
                indent=2,
            )
        )
    output.write_text(
        json.dumps(
            dict(case=args.case, duration_seconds=monotonic() - start, result=value),
            indent=2,
        )
    )
    print(
        json.dumps(
            {
                "case": args.case,
                "seconds": round(monotonic() - start, 2),
                "jev_calls_so_far": len(calls),
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
