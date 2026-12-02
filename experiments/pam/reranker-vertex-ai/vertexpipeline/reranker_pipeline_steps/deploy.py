"""Deploy the gate's candidate to the production Vertex AI endpoint.

Runs only after gate.py writes decision ``deploy``. Steps:
1. Read <runs_root>/<job_name>/gate/gate.json and check the candidate's weights
   against the SHA-256 in its manifest and in the gate record.
2. Upload a Vertex AI Model that serves those weights with serve.py in the CPU
   image (the weights stay in the runs bucket and are read at container start).
3. Deploy it to the endpoint with 100% of traffic, then undeploy every other
   model on the endpoint, so the endpoint always serves the latest passed run.
4. Write <runs_root>/<job_name>/deploy/deployment.json.

Calls go to the Vertex AI REST API with the step's service-account token, in the
same way common.read_secret reads Secret Manager; no extra client library.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

from . import common

_ENDPOINT = re.compile(r"projects/([a-z0-9-]{1,63})/locations/([a-z0-9-]{1,63})/endpoints/([a-z0-9-]{1,63})")
_SERVICE_ACCOUNT = re.compile(r"[a-z0-9-]{6,30}@[a-z0-9-]{6,30}\.iam\.gserviceaccount\.com")
_MACHINE = re.compile(r"[a-z0-9]+-[a-z0-9-]+")
_LABEL = re.compile(r"[^a-z0-9_-]")
SERVE_COMMAND = ["python", "-m", "reranker_pipeline_steps.serve"]
SERVE_PORT = 8080
POLL_SECONDS = 15
OPERATION_TIMEOUT_SECONDS = 60 * 60
MAX_REPLICAS = 10


def label(value):
    return _LABEL.sub("-", str(value).lower())[:63]


def wait(api, operation, what):
    """Poll a long-running Vertex AI operation until done; return its response."""
    deadline = time.monotonic() + OPERATION_TIMEOUT_SECONDS
    while not operation.get("done"):
        if time.monotonic() > deadline:
            raise common.StepError(f"{what} did not finish within {OPERATION_TIMEOUT_SECONDS // 60} minutes.",
                                   code="operation_timeout")
        time.sleep(POLL_SECONDS)
        operation = common.api_request("GET", f"{api}/{operation['name']}", code="operation_poll_failed")
    if "error" in operation:
        message = str(operation["error"].get("message", ""))[:500]
        raise common.StepError(f"{what} failed: {message}", code="operation_failed")
    return operation.get("response", {})


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.deploy", description=__doc__.splitlines()[0])
    parser.add_argument("--runs-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    parser.add_argument("--endpoint", required=True, help="projects/P/locations/L/endpoints/E")
    parser.add_argument("--serving-image", required=True, help="Image digest that runs serve.py")
    parser.add_argument("--serving-service-account", required=True, help="Identity the deployed model runs as")
    parser.add_argument("--machine-type", required=True)
    parser.add_argument("--min-replicas", required=True, type=int)
    parser.add_argument("--max-replicas", required=True, type=int)
    args = parser.parse_args(argv)
    log = common.setup_logging("deploy", args.job_name)

    def body():
        match = _ENDPOINT.fullmatch(args.endpoint)
        if not match:
            raise common.StepError("endpoint must look like projects/P/locations/L/endpoints/E.", code="invalid_endpoint")
        project, location, _ = match.groups()
        if not _SERVICE_ACCOUNT.fullmatch(args.serving_service_account):
            raise common.StepError("serving_service_account must be a service-account email.",
                                   code="invalid_service_account")
        if not _MACHINE.fullmatch(args.machine_type):
            raise common.StepError("machine_type is not a machine type name.", code="invalid_machine_type")
        if not 1 <= args.min_replicas <= args.max_replicas <= MAX_REPLICAS:
            raise common.StepError(f"Replicas must satisfy 1 <= min <= max <= {MAX_REPLICAS}.", code="invalid_replicas")
        if not args.serving_image or args.serving_image.startswith("__"):
            raise common.StepError("serving_image was not substituted with an image digest.", code="invalid_image")

        job_path, job_uri = common.job_dir(args.runs_root, args.job_name)
        gate = json.loads(Path(job_path, "gate/gate.json").read_text(encoding="utf-8"))
        candidate = gate.get("candidate")
        if not gate.get("passed") or gate.get("decision") != "deploy" or not candidate:
            raise common.StepError("The gate did not approve a deployment.", code="gate_not_passed")
        manifest = json.loads(Path(job_path, candidate, "manifest.json").read_text(encoding="utf-8"))
        expected = manifest["trained_weights_sha256"]["crossencoder"]
        gated = {r["run"]: r for r in gate["runs"]}[candidate]
        actual = sha256(Path(job_path, candidate, "crossencoder/model/model.safetensors"))
        if not expected == gated["weights_sha256"] == actual:
            raise common.StepError(f"Weights of {candidate} do not match the manifest and gate record.",
                                   code="weights_mismatch")

        api = f"https://{location}-aiplatform.googleapis.com/v1"
        model_uri = f"{job_uri}/{candidate}/crossencoder/model"
        version = f"{args.job_name}/{candidate}"
        fields = {"endpoint": args.endpoint, "candidate": candidate, "model_uri": model_uri,
                  "weights_sha256": actual, "mrr_at_5": gated["after"]}
        log.info("deploy_started", extra=fields)

        upload = common.api_request("POST", f"{api}/projects/{project}/locations/{location}/models:upload", {
            "model": {
                "displayName": f"reranker-{args.job_name}-{candidate}"[:128],
                "description": f"Reranker {version}: MRR@5 {gated['before']:.4f} -> {gated['after']:.4f} "
                               f"on development rows; weights sha256 {actual}.",
                "labels": {"pipeline_job": label(args.job_name), "run": label(candidate),
                           "weights_sha256": label(actual[:63])},
                "containerSpec": {
                    "imageUri": args.serving_image,
                    "command": SERVE_COMMAND,
                    "env": [
                        {"name": "MODEL_GCS_URI", "value": model_uri},
                        {"name": "MODEL_SHA256", "value": actual},
                        {"name": "MODEL_VERSION", "value": version},
                    ],
                    "ports": [{"containerPort": SERVE_PORT}],
                    "predictRoute": "/predict",
                    "healthRoute": "/health",
                },
            },
        }, code="model_upload_failed")
        model = wait(api, upload, "Model upload")["model"]
        log.info("model_uploaded", extra={**fields, "model": model})

        deploy = common.api_request("POST", f"{api}/{args.endpoint}:deployModel", {
            "deployedModel": {
                "model": model,
                "displayName": f"reranker-{candidate}",
                "serviceAccount": args.serving_service_account,
                "dedicatedResources": {
                    "machineSpec": {"machineType": args.machine_type},
                    "minReplicaCount": args.min_replicas,
                    "maxReplicaCount": args.max_replicas,
                },
            },
            "trafficSplit": {"0": 100},
        }, code="deploy_failed")
        deployed_id = wait(api, deploy, "Model deployment")["deployedModel"]["id"]
        record = {
            "pipeline_job": args.job_name, "candidate": candidate, "model": model, "deployed_model_id": deployed_id,
            "endpoint": args.endpoint, "predict_url": f"{api}/{args.endpoint}:predict", "model_uri": model_uri,
            "weights_sha256": actual, "mrr_at_5_before": gated["before"], "mrr_at_5_after": gated["after"],
            "machine_type": args.machine_type, "min_replicas": args.min_replicas, "max_replicas": args.max_replicas,
        }
        output = Path(job_path, "deploy")
        output.mkdir(exist_ok=False)
        (output / "deployment.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        log.info("model_deployed", extra={**fields, "model": model, "deployed_model_id": deployed_id})

        endpoint = common.api_request("GET", f"{api}/{args.endpoint}", code="endpoint_read_failed")
        previous = [m["id"] for m in endpoint.get("deployedModels", []) if m["id"] != deployed_id]
        for old in previous:
            try:
                undeploy = common.api_request("POST", f"{api}/{args.endpoint}:undeployModel",
                                              {"deployedModelId": old}, code="undeploy_failed")
                wait(api, undeploy, f"Undeploying {old}")
            except common.StepError as exc:
                # The new model already takes all traffic; the old one only costs money.
                raise common.StepError(f"{deployed_id} is live with 100% of traffic, but undeploying the "
                                       f"previous model {old} failed: {exc}", code="undeploy_failed") from None
            log.info("previous_model_undeployed", extra={"endpoint": args.endpoint, "deployed_model_id": old})
        return 0

    return common.run_step(log, {
        "runs_root": args.runs_root[:512], "endpoint": args.endpoint[:512], "machine_type": args.machine_type[:64],
        "min_replicas": args.min_replicas, "max_replicas": args.max_replicas,
    }, body)


if __name__ == "__main__":
    sys.exit(main())
