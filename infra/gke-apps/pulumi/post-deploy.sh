#!/usr/bin/env bash
# Run by .github/workflows/deploy-gke-apps.yml after `pulumi up`, in this directory.
#   INGEST=true  run the ingest job template once and wait for it (needs the chroma
#                and ingest components)
#   SMOKE=true   smoke-check the GKE API URL, in-cluster RAG's /ready when the rag
#                component exists and in-cluster ERE's bundle readiness when the ere
#                component exists
# Uses PULUMI_STACK from the workflow. Touches only the GKE cluster.
set -euo pipefail

INGEST="${INGEST:-false}"
SMOKE="${SMOKE:-true}"
NAMESPACE=antagonist

components="$(pulumi stack output components --json --stack "$PULUMI_STACK")"
has() { python3 -c 'import json,sys; sys.exit(0 if sys.argv[1] in json.loads(sys.argv[2]) else 1)' "$1" "$components"; }

if [[ "$INGEST" == true ]] || [[ "$SMOKE" == true ]]; then
  gcloud components install gke-gcloud-auth-plugin --quiet
  gcloud container clusters get-credentials antagonist-gke --region us-central1 \
    --project "$(pulumi config get gcp:project --stack "$PULUMI_STACK")"
fi

if [[ "$INGEST" == true ]]; then
  has ingest || { echo "INGEST=true needs the ingest component" >&2; exit 1; }
  job="ingest-$(date -u +%Y%m%d%H%M%S)"
  kubectl -n "$NAMESPACE" create job --from=cronjob/ingest "$job"
  kubectl -n "$NAMESPACE" wait --for=condition=complete "job/$job" --timeout=60m
  kubectl -n "$NAMESPACE" logs "job/$job" --tail=5
fi

if [[ "$SMOKE" == true ]]; then
  kubectl -n "$NAMESPACE" rollout status deployment/api --timeout=10m
  kubectl -n "$NAMESPACE" rollout status deployment/worker --timeout=10m
  python3 ../../../scripts/post_deploy_smoke.py --check api \
    --api-url "$(pulumi stack output gkeUrl --stack "$PULUMI_STACK")" \
    --web-url https://the-antagonist-513806.web.app
  if has rag; then
    kubectl -n "$NAMESPACE" rollout status deployment/rag --timeout=10m
    kubectl get --raw "/api/v1/namespaces/$NAMESPACE/services/rag:8001/proxy/ready"
    echo
  fi
  if has ere; then
    kubectl -n "$NAMESPACE" rollout status deployment/ere --timeout=10m
    kubectl get --raw "/api/v1/namespaces/$NAMESPACE/services/ere:8003/proxy/api/v1/ready"
    echo
  fi
fi
