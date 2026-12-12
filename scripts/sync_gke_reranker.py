"""Roll GKE RAG only to a confirmed release, then verify the loaded manifest.

The same job runs after code-triggered training and periodically for monthly
Vertex publications. It never trains, changes thresholds or rewrites pointers.
"""

import argparse
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def run(*args):
    return subprocess.check_output([shutil.which(args[0]) or args[0], *args[1:]], text=True)


def release_identity(pointer):
    digest, version, job = (pointer.get(key, "") for key in ("manifest_sha256", "model_version", "pipeline_job"))
    if pointer.get("schema") != 1 or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid release schema or manifest hash")
    if not re.fullmatch(r"cross-encoder-[a-f0-9]{16}", version) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}", job):
        raise ValueError("Invalid model or pipeline identity")
    return digest, version, job


def confirmed(pointer, publication):
    identity = release_identity(pointer)
    if release_identity(publication) != identity:
        raise ValueError("Publication and current pointer identify different releases")
    if publication.get("status") != "confirmed":
        raise ValueError("Cloud Run publication has not been confirmed")
    return identity


def loaded(ready, identity):
    reranker = ready.get("reranker", {})
    release = reranker.get("release", {})
    return (ready.get("ready") is True and reranker.get("available") is True
            and release.get("manifest_sha256") == identity[0]
            and reranker.get("model_version") == identity[1]
            and release.get("error_type") is None)


def synchronize(read_pointer, read_publication, read_ready, rollout, sleep=time.sleep):
    pointer = read_pointer()
    identity = confirmed(pointer, read_publication(release_identity(pointer)[2]))
    before = read_ready()
    if loaded(before, identity):
        return {"status": "already_current", "manifest_sha256": identity[0], "model_version": identity[1], "pipeline_job": identity[2]}
    # A newer publisher must not be mistaken for the model this rollout approved.
    if release_identity(read_pointer()) != identity:
        raise ValueError("Release changed before rollout; retry on the next synchronization")
    rollout(identity[0])
    for _ in range(18):
        if release_identity(read_pointer()) != identity:
            raise ValueError("Release changed during rollout; retry on the next synchronization")
        ready = read_ready()
        if loaded(ready, identity):
            return {"status": "updated", "manifest_sha256": identity[0], "model_version": identity[1], "pipeline_job": identity[2]}
        sleep(10)
    raise ValueError("GKE did not load the confirmed manifest; inspect the failed sync and RAG readiness")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--releases", default="gs://the-antagonist-513806-reranker-releases")
    parser.add_argument("--namespace", default="antagonist")
    parser.add_argument("--output", type=Path, default=Path("artifacts/gke-model-sync.json"))
    args = parser.parse_args()
    if not re.fullmatch(r"gs://[a-z0-9][a-z0-9.-]+(?:/[a-zA-Z0-9_-]+)*", args.releases):
        raise ValueError("Invalid release location")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.namespace):
        raise ValueError("Invalid namespace")

    def read_json(path):
        return json.loads(run("gcloud", "storage", "cat", args.releases + "/" + path))

    def read_ready():
        return json.loads(run("kubectl", "get", "--raw", f"/api/v1/namespaces/{args.namespace}/services/rag:8001/proxy/ready"))

    def rollout(digest):
        patch = {"spec": {"template": {"metadata": {"annotations": {"antagonist/model-manifest": digest}}}}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "patch.json"
            path.write_text(json.dumps(patch), encoding="utf-8")
            run("kubectl", "-n", args.namespace, "patch", "deployment", "rag", "--type=merge", "--patch-file", str(path))
        print(run("kubectl", "-n", args.namespace, "rollout", "status", "deployment/rag", "--timeout=15m"), flush=True)

    result = synchronize(lambda: read_json("current.json"), lambda job: read_json("published/" + job + ".json"), read_ready, rollout)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
