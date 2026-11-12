"""Export one pipeline job's W&B runs into the repository as evidence.

Writes runs.json (config, tags, summary and link per run) and history.csv (every
logged training step) under evidence/wandb/<job>/. Needs WANDB_API_KEY.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import wandb

HERE = Path(__file__).resolve().parent
ENTITY = "pamelafahim-hlaing"
PROJECT = "reranker-vertex-ai"
CONFIG_KEYS = (
    "run_kind", "device", "accelerator", "image", "seed", "epochs", "learning_rate",
    "cross_batch_size", "negative_count", "max_length", "document_version",
)
HISTORY_KEYS = ("train/global_step", "train/epoch", "train/loss", "train/learning_rate", "train/grad_norm")


def export(job: str, output: Path) -> None:
    runs = sorted(wandb.Api().runs(f"{ENTITY}/{PROJECT}", filters={"group": job}), key=lambda run: run.name)
    if not runs:
        raise SystemExit(f"no W&B runs in group {job}")
    output.mkdir(parents=True, exist_ok=False)
    records = [
        {
            "name": run.name, "id": run.id, "url": run.url, "group": run.group, "state": run.state,
            "tags": run.tags, "created_at": run.created_at,
            "config": {key: run.config.get(key) for key in CONFIG_KEYS},
            "summary": {key: value for key, value in run.summary._json_dict.items() if not key.startswith("_")},
        }
        for run in runs
    ]
    (output / "runs.json").write_text(json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (output / "history.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("run", *HISTORY_KEYS))
        for run in runs:
            for row in run.scan_history(keys=list(HISTORY_KEYS)):
                if row.get("train/loss") is not None:  # skips the end-of-training summary row
                    writer.writerow((run.name, *(row.get(key) for key in HISTORY_KEYS)))
    print(f"exported {len(runs)} runs to {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", required=True, help="Vertex pipeline job ID (the W&B group)")
    args = parser.parse_args()
    export(args.job, HERE / "evidence" / "wandb" / args.job)


if __name__ == "__main__":
    main()
