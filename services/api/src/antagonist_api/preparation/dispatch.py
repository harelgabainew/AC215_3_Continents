"""Durable Claim outbox on the same private worker/queue as Discussion."""

import base64
import hashlib
import json
from datetime import datetime

import httpx

from ..jobs.storage import StoreUnavailable
from .repository import PreparationError


def send(dispatcher, value):
    body = {"session_id": value["id"], "revision": value["revision"], "work": value["work"],
            "configuration": value["configuration"]}
    identity = json.dumps([body, value["outbox"].get("round", 0)], sort_keys=True)
    task = {"name": dispatcher.parent + "/tasks/claim-" + hashlib.sha256(identity.encode()).hexdigest(),
        "dispatchDeadline": "360s", "httpRequest": {"httpMethod": "POST",
        "url": dispatcher.settings.worker_url.rstrip("/") + "/internal/preparations/run",
        "headers": {"Content-Type": "application/json"}, "body": base64.b64encode(json.dumps(body).encode()).decode(),
        "oidcToken": {"serviceAccountEmail": dispatcher.settings.task_service_account,
                      "audience": dispatcher.settings.worker_url.rstrip("/")}}}
    try:
        with httpx.Client(transport=dispatcher.transport, timeout=15, follow_redirects=False) as client:
            response = client.post("https://cloudtasks.googleapis.com/v2/" + dispatcher.parent + "/tasks", json={"task":task},
                headers={"Authorization": "Bearer " + dispatcher.token()})
            if response.status_code != 409:
                response.raise_for_status()
    except httpx.HTTPError:
        raise StoreUnavailable("Claim preparation dispatch unavailable") from None


def reconcile_preparations(repo, dispatcher):
    dispatched = 0
    for sid, entry in list(repo.pending().items())[:512]:
        if entry["status"] not in {"queued", "running"}:
            continue
        try:
            value = repo.recover(sid, entry["owner"])
            if value["status"] != "queued":
                continue
            sent = value["outbox"].get("sent_at")
            if not value["outbox"]["pending"] and sent and (repo.clock() - datetime.fromisoformat(sent)).total_seconds() < 600:
                continue
            if sent:
                value = repo.redispatch(sid, entry["owner"], value["revision"])
            send(dispatcher, value)
            repo.dispatched(sid, entry["owner"], value["revision"], value["work"])
            dispatched += 1
            if dispatched >= repo.max_active:
                break
        except PreparationError:
            continue  # Expired/cancelled/revised sessions cannot be dispatched.
    return dispatched
