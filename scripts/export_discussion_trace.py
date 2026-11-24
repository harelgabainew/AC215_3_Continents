"""Export allowlisted DiscussionJob metadata without participant text or prose.

Evaluation utility only; never imported by production. Source/statement IDs are
replaced by local aliases, unknown codes/models by fingerprints. Dates, catalog
series, statuses and token counts remain useful metadata, not anonymous data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

from antagonist_contracts import DiscussionJob

ROOT = Path(__file__).resolve().parents[1]
MAX_INPUT_BYTES = 1_000_000
KNOWN_MODELS = {"gemini-3.8-flash"}
KNOWN_CODES = {
    "CANCELLED", "JOB_DEADLINE", "BUDGET_EXHAUSTED", "STAGE_FAILED", "STALE_LEASE",
    "INCOMPATIBLE_JOB_VERSION", "RESULT_SIZE_LIMIT", "SYNTHESIS_DISABLED",
    "classification_unavailable", "verification_dependency_unavailable", "case_unavailable",
    "generation_disabled", "generation_truncated", "generation_incomplete",
    "generation_usage_invalid", "generation_token_limit", "generation_context_limit",
    "generation_provider_error", "generation_validation_failed", "generation_response_limit",
    "generation_configuration_invalid", "generation_deadline_exceeded",
    "generation_tool_call_rejected", "vertex_credentials_unavailable", "vertex_configuration_invalid",
    "generated_url_rejected", "uncited_number_rejected", "unverified_promotion_rejected",
    "cancelled", "timeout", "invalid_response", "service_failure", "not_configured",
    "unsupported_profile", "unsupported_metric", "unsupported_relationship", "factual_gate_failed",
    "factual_gate_unresolved", "bundle_unavailable", "report_available",
    "service_unavailable", "ambiguous_metric", "metric_mismatch", "missing_factual_check",
    "unsupported_period", "unsupported_structure",
}
KNOWN_CODES |= {f"generation_http_{status}" for status in range(400, 600)}


def fingerprint(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest() if value else None


def code(value):
    return {"value": value if value in KNOWN_CODES else None, "sha256": fingerprint(value)}


def identity(value):
    return {"known_model": value if value in KNOWN_MODELS else None, "sha256": fingerprint(value)}


def iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def load_json(raw):
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("Input exceeds the export limit")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("Invalid JSON number")))


def export_trace(payload):
    job = DiscussionJob.model_validate(payload)
    catalog = json.loads((ROOT / "configs/fred_catalog.json").read_text(encoding="utf-8"))
    series_allowlist = {item["id"] for item in catalog["series"]}
    aliases = {source.id: f"source_{i}" for i, source in enumerate(job.request.sources, 1)}
    stages = []
    for stage in job.stages:
        kind, _, source_id = stage.id.partition(":")
        stages.append({"kind": kind if kind in {"classify", "verify", "assemble", "support", "oppose", "arbiter"} else "unknown",
                       "source_id": aliases.get(source_id), "status": stage.status,
                       "attempts": stage.attempts, "error": code(stage.error_code)})
    output = {"trace_schema": "discussion-redacted-1", "job_sha256": fingerprint(job.job_id),
              "status": job.status, "revision": job.revision,
              "reference_date": job.time_context.reference_date.isoformat(),
              "error": code(job.error_code), "stages": stages, "sources": [], "roles": [],
              "usage": {"scope": "reported_role_tokens_only", "input_tokens": 0, "output_tokens": 0},
              "redaction": {"source_ids_aliased": True, "free_text_omitted": True,
                            "unknown_codes_and_models_fingerprinted": True,
                            "not_an_anonymity_guarantee": True}}
    by_source = {record.source.id: record for record in job.result.sources} if job.result else {}
    for original in job.request.sources:
        record = by_source.get(original.id)
        source = {"source_id": aliases[original.id], "reply_to": aliases.get(original.reply_to),
                  "status": record.status if record else "pending", "claims": [], "relationships": []}
        if record:
            source["classification"] = {"status": record.classification.status, "stance": record.classification.stance,
                "relevance": record.classification.relevance, "target_kind": record.classification.target_kind,
                "content_types": record.classification.content_types}
            source["mentions"] = [{"binding_status": m.binding_status, "attribution": m.attribution,
                                   "attributed_source_id": aliases.get(m.attributed_source_id), "endorsement": m.endorsement}
                                  for m in record.mentions]
            source["error"] = code(record.error_code)
        analysis = record.analysis if record else None
        if analysis:
            source["model"] = identity(analysis.model_version)
            bound = {m.statement_id for m in record.mentions if m.binding_status == "bound"}
            statement_ids = {s.id: f"statement_{i}" for i, s in enumerate(analysis.argument.statements, 1)} if analysis.argument else {}
            for i, result in enumerate(analysis.claim_results, 1):
                claim = result.claim
                candidates = {s for s in [claim.series_id, *(o.series_id for o in result.observations)] if s}
                source["claims"].append({"claim_id": f"claim_{i}", "statement_id": statement_ids.get(claim.claim_id),
                    "binding_status": "bound" if claim.claim_id in bound else "unbound",
                    "series_ids": sorted(candidates & series_allowlist),
                    "unknown_series_count": len(candidates - series_allowlist),
                    "period_a": iso_date(claim.period_a), "period_b": iso_date(claim.period_b),
                    "observation_dates": sorted({value for o in result.observations if (value := iso_date(o.date))}),
                    "transformation": claim.transformation, "comparison_basis": claim.comparison_basis,
                    "eligibility": result.eligibility, "verdict": result.verdict})
            source["executions"] = [{"statement_id": statement_ids.get(e.statement_id), "status": e.status} for e in analysis.executions]
            for i, relationship in enumerate(analysis.relationships, 1):
                source["relationships"].append({"relationship_id": f"relationship_{i}",
                    "required_statement_ids": [statement_ids.get(s) for s in relationship.required_statement_ids],
                    "binding_status": "bound" if set(relationship.required_statement_ids) <= bound else "withheld",
                    "gate": relationship.gate, "assessment_status": relationship.assessment_status,
                    "ere_status": relationship.ere_status, "ere_code": code(relationship.ere_code)})
        output["sources"].append(source)
    if job.result:
        for name in ("support", "oppose", "arbiter"):
            role = getattr(job.result.roles, name)
            output["roles"].append({"role": name, "status": role.status, "semantic_status": role.semantic_status,
                "model": identity(role.model), "prompt_sha256": fingerprint(role.prompt_version),
                "error": code(role.error_code), "input_tokens": role.input_tokens, "output_tokens": role.output_tokens})
            output["usage"]["input_tokens"] += role.input_tokens
            output["usage"]["output_tokens"] += role.output_tokens
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Saved public DiscussionJob JSON, such as the owner export")
    parser.add_argument("--output", required=True, type=Path, help="New metadata-only JSON file; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("Separate output required")
        with args.input.open("rb") as stream:
            payload = load_json(stream.read(MAX_INPUT_BYTES + 1))
        text = json.dumps(export_trace(payload), indent=2, ensure_ascii=True, allow_nan=False) + "\n"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(text)
    except (ValueError, TypeError, KeyError, OSError):
        print("Trace export failed: check the job JSON, size and new output path. Input details are not printed.", file=sys.stderr)
        return 2
    print("Redacted metadata trace saved. Review permitted metadata before sharing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
