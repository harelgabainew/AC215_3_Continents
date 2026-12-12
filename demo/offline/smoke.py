"""Exercise real local routes, saved Claim/Discussion reports and abstention."""
import json
import time
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = "http://127.0.0.1:8000/api/v1"


def call(path, data=None):
    request = Request(BASE + path, data=None if data is None else json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "Idempotency-Key": "offline-smoke-" + uuid4().hex})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def wait(path):
    for _ in range(100):
        value = call(path)
        if value["status"] not in {"queued", "running"}:
            return value
        time.sleep(0.2)
    raise RuntimeError("Offline worker did not complete")


def main():
    assert call("/ready")["mode"] == "fixture"
    examples = call("/offline")
    request = {"source": {"id": "claim", "text": examples["claim"]}, "evidence_first": True, "reference_date": "2026-12-12"}
    created = call("/preparations", request)
    path = "/preparations/" + created["id"]
    claim = wait(path)
    assert claim["analysis"]["execution_mode"] == "fixture" and claim["analysis"]["claim_results"]
    call(path + "/assessment", {"expected_revision": claim["revision"]})
    claim = wait(path)
    assert claim["assessment"]["status"] == "completed", claim.get("error")
    assert call(path)["analysis"] == claim["analysis"]
    request = examples["discussion"]
    request["evidence_first"] = True
    request["suggest_focus"] = False
    created = call("/discussions", request)
    path = "/discussions/" + created["job_id"]
    discussion = wait(path)
    assert discussion["status"] in {"completed", "partial"}, discussion.get("error_code")
    assert all(role["status"] == "completed" for role in discussion["result"]["roles"].values())
    assert call(path)["result"] == discussion["result"]
    unknown = call("/analyze", {"input_type": "single_claim", "text": "An unrecorded claim must not receive a fabricated factual verdict."})
    assert unknown["execution_mode"] == "fixture" and not unknown["claim_results"]
    print(json.dumps({"offline_smoke": "passed", "claim_id": claim["id"],
        "discussion_id": discussion["job_id"], "saved_reports": True, "unmatched_input": "abstained"}))


if __name__ == "__main__":
    main()
