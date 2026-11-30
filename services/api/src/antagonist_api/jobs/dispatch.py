"""Recoverable outbox: deterministic Cloud Task names tolerate enqueue/ack gaps."""
import base64
import hashlib
import json
from urllib.parse import quote

import httpx

from .repository import TERMINAL, JobError
from .storage import MetadataAccessToken, StoreUnavailable


class CloudTasksDispatcher:
    def __init__(self, settings, *, token=None, transport=None):
        self.settings, self.transport = settings, transport
        self.token = token or MetadataAccessToken()
        if not all((settings.queue_project, settings.queue_location, settings.queue_name, settings.worker_url, settings.task_service_account)):
            raise ValueError("Cloud task queue, worker URL and identity must be configured")
        if not settings.worker_url.startswith("https://"):
            raise ValueError("Cloud task worker must use HTTPS")
        self.parent = "projects/{}/locations/{}/queues/{}".format(*(quote(v, safe="") for v in (settings.queue_project, settings.queue_location, settings.queue_name)))

    def send(self, job):
        stage = next((s["id"] for s in job["stages"] if s["status"] == "pending"), None)
        if stage is None:
            return
        generation = job["outbox"]["generation"]
        task_id = hashlib.sha256(f"{job['job_id']}:{job['dispatch_token']}:{stage}:{generation}".encode()).hexdigest()
        body = {"job_id": job["job_id"], "stage_id": stage, "input_revision": job["input_revision"], "generation": generation, "dispatch_token": job["dispatch_token"]}
        task = {"name": self.parent + "/tasks/" + task_id,
                "dispatchDeadline": f"{self.settings.stage_timeout + 30}s",
                "httpRequest": {"httpMethod": "POST", "url": self.settings.worker_url.rstrip("/") + "/internal/discussions/run",
                    "headers": {"Content-Type": "application/json", "X-Request-ID": job["job_id"]},
                    "body": base64.b64encode(json.dumps(body).encode()).decode(),
                    "oidcToken": {"serviceAccountEmail": self.settings.task_service_account, "audience": self.settings.worker_url.rstrip("/")}}}
        try:
            with httpx.Client(transport=self.transport, timeout=15, follow_redirects=False) as client:
                response = client.post("https://cloudtasks.googleapis.com/v2/" + self.parent + "/tasks", json={"task": task}, headers={"Authorization": "Bearer " + self.token()})
                if response.status_code != 409:
                    response.raise_for_status()
        except httpx.HTTPError:
            raise StoreUnavailable("Discussion dispatch is unavailable") from None


def reconcile(repository, dispatcher=None, runner=None):
    """Bounded pass over admitted jobs only; does not scan arbitrary user documents."""
    processed = 0
    for job_id in repository.candidates()[:repository.settings.max_active_jobs]:
        try:
            repository.recover(job_id)
            job = repository.get(job_id)
            if job["status"] in TERMINAL or job["status"] in {"cancel_requested", "waiting"} or job["lease"]:
                continue
            if not repository.settings.dispatch_enabled:
                continue
            if runner is not None:
                processed += int(runner.run(job_id))
            elif dispatcher is not None and job["outbox"]["pending"]:
                dispatcher.send(job)
                repository.dispatched(job_id, job["outbox"]["generation"])
                processed += 1
        except JobError as exc:
            if exc.status != 404:
                raise
    return processed
