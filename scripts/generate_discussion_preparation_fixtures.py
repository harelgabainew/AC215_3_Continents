"""Generate offline browser fixtures through the real durable v2 workflow.

Uses controlled test providers; never run against a user's data or live services.
"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from antagonist_api.jobs.repository import public
from tests.unit.test_discussion_prepared_workflow import advance, answer, execute, setup

root = Path(__file__).resolve().parents[1] / "packages/contracts/examples"


def save(name, repo, jid):
    value = public(repo.get(jid)).model_dump(mode="json")
    (root / f"discussion_job.{name}.json").write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


with TemporaryDirectory() as directory:
    repo, runner, jid, reads, engine = setup(Path(directory))
    advance(repo, runner, jid)
    save("waiting", repo, jid)
    execute(repo, jid)
    partial = advance(repo, runner, jid)
    save("partial", repo, jid)
    repo.preparation_action(jid, "owner", answer(partial), "answer-browser-001")
    advance(repo, runner, jid)
    save("clarified", repo, jid)
    execute(repo, jid, 1)
    advance(repo, runner, jid)
    save("reused", repo, jid)

    repo.preparation_action(jid, "owner", {"kind":"focus", "expected_revision":1, "focus":{"text":"Household wellbeing", "source_id":None, "kind":"normative"}}, "focus-browser-01")
    save("focus", repo, jid)
