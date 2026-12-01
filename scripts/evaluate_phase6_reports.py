"""Generate reports from recorded real Phase 6 checks, retaining the shared USD cap."""

import argparse
import json
import sys
from pathlib import Path
from time import monotonic
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from discussion_validation_budget import BudgetedGenerator, ValidationBudget

from antagonist_api.discussion.generation import (
    GenerationClient,
    generate_role,
)
from antagonist_api.preparation.assessment import generate
from antagonist_contracts.discussion import DiscussionResult

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--allow-live', action='store_true')
parser.add_argument('--evidence', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--ledger', type=Path, required=True)
args = parser.parse_args()
if not args.allow_live:
    parser.error('Explicit bounded live validation authorization is required')
out = args.output
out.mkdir(exist_ok=False)
ledger = ValidationBudget(
    args.ledger, require_existing=True
)
(out / "budget-before.json").write_text(json.dumps(ledger.report(), indent=2))
bounded = BudgetedGenerator(GenerationClient.from_env(), ledger)
started = monotonic()
calls = []


class Control:
    def check(self):
        if monotonic() - started > 1000:
            raise ValueError("Batch deadline")

    def begin_call(self, *args):
        self.check()
        return str(uuid4())

    def finish_call(self, *args):
        self.check()

    def charge(self, *args):
        self.check()


class Recorder:
    def generate(self, messages, schema, control):
        # Count prior recorded calls in this evidence batch, including failures.
        prior = sum(len(json.loads(p.read_text())) for p in args.evidence.glob('agent-generation*/calls.json') if p.parent != out)
        if len(calls) >= 4 or prior + len(calls) >= 8:
            raise ValueError("Phase 6 report batch ceiling")
        row = dict(number=len(calls) + 1, status="attempted")
        calls.append(row)
        path = out / ("call-" + str(row["number"]) + ".json")
        path.write_text(json.dumps(dict(messages=messages, schema=schema), indent=2))
        try:
            result, usage = bounded.generate(messages, schema, control)
            row.update(status="completed", usage=usage)
            path.write_text(
                json.dumps(
                    dict(messages=messages, schema=schema, result=result, usage=usage),
                    indent=2,
                )
            )
            return result, usage
        finally:
            (out / "calls.json").write_text(json.dumps(calls, indent=2))
            (out / "budget-after.json").write_text(
                json.dumps(ledger.report(), indent=2)
            )


recorder = Recorder()
control = Control()
claim = json.loads(
    (args.evidence / "live-application/claim-pce-corrected.json").read_text()
)["result"]
value = dict(
    request={"source": {"id": "claim", "text": claim["argument"]["submitted_text"]}},
    revision=0,
    analysis=claim,
    assessments=claim["relationships"],
    result=None,
    receipts={},
    usable_receipts={},
)
assessment = generate(value, recorder, control)
(out / "claim-assessment.json").write_text(assessment.model_dump_json(indent=2))
print("Claim assessment", assessment.status, assessment.error_code, flush=True)
record = DiscussionResult.model_validate(
    json.loads((args.evidence / "live-application/discussion-combined.json").read_text())[
        "result"
    ]
)
for name in ("support", "oppose", "arbiter"):
    role = generate_role(record, name, recorder, control)
    setattr(record.roles, name, role)
    (out / (name + ".json")).write_text(role.model_dump_json(indent=2))
    print(name, role.status, role.error_code, flush=True)
(out / "discussion-with-roles.json").write_text(record.model_dump_json(indent=2))
