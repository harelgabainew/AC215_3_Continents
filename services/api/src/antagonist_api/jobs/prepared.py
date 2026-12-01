"""Parent-owned Discussion preparation transitions; no new child allowance."""


from antagonist_contracts.discussion import DiscussionFocus, DiscussionRequest
from antagonist_contracts.preparation import (
    PreparationRequest,
    PreparationResult,
    validate_answer_reference,
)

from .repository import JobError, digest, iso


def initial_stages(request):
    names = [f"{kind}:{s.id}" for s in request.sources for kind in ("classify", "prepare")]
    if request.evidence_first:
        names = [f"{kind}:{s.id}" for s in request.sources for kind in ("classify", "verify")]
    if request.suggest_focus:
        names.insert(0, "focus")
    names += ([] if request.evidence_first else [f"verify:{s.id}" for s in request.sources]) + ["assemble"]
    if not request.facts_only:
        names += ["support", "oppose", "arbiter"]
    return [dict(id=name, status="pending", attempts=0, error_code=None) for name in names]


def apply_action(repo, job, ledger, now, owner, action, key):
    if job["owner"] != owner:
        raise JobError("NOT_FOUND", 404)
    if job["schema_version"] != "discussion-2.0":
        raise JobError("PREPARATION_NOT_SUPPORTED")
    if not isinstance(key, str) or not 8 <= len(key) <= 128:
        raise JobError("INVALID_IDEMPOTENCY_KEY", 422)
    signature = digest(action)
    prior = job["actions"].get(key)
    if prior:
        if prior != signature:
            raise JobError("IDEMPOTENCY_CONFLICT")
        return
    if (job["lease"] or job["status"] not in {"waiting", "partial", "completed"}
            or job["deadline_at"] <= iso(now)):
        raise JobError("NOT_WAITING")
    if action.get("expected_revision") != job["evidence_revision"]:
        raise JobError("STALE_REVISION")
    if len(job["actions"]) >= 24:
        raise JobError("ACTION_LIMIT")
    kind = action.get("kind")
    allowed = {"kind", "expected_revision", "source_id", "answer", "allow_partial", "focus", "facts_only", "corrections"}
    if set(action) - allowed:
        raise JobError("INVALID_ACTION", 422)
    if job["request"].get("evidence_first"):
        from ..discussion.recovery import apply_recovery_action
        apply_recovery_action(repo, job, action)
    elif kind == "execute":
        prepared = [v["preparation"] for k, v in job["checkpoints"].items() if k.startswith("prepare:") and "preparation" in v]
        if not action.get("allow_partial") and (len(prepared) != len(DiscussionRequest.model_validate(job["request"]).sources)
                or any(p["status"] != "ready" for p in prepared)):
            raise JobError("PARTIAL_REVIEW_REQUIRED")
        job["preparation_approved"] = True
    elif kind == "answer":
        sid = action.get("source_id")
        record = job["checkpoints"].get("prepare:" + str(sid))
        if not record or "preparation" not in record:
            raise JobError("UNKNOWN_PREPARATION")
        try:
            answer = validate_answer_reference(record["preparation"], action.get("answer", {}))
        except ValueError:
            raise JobError("INVALID_ANSWER_REFERENCE", 422) from None
        prepared = PreparationResult.model_validate(record["preparation"])
        question = next(q for q in prepared.questions if q.id == answer.question_id)
        request = PreparationRequest.model_validate({**prepared.request.model_dump(), "context": [
            *prepared.request.context,
            dict(id="answer_" + digest(key)[:16], source_id=sid, origin="user_answer",
                 text=f"Question: {question.text}\nAnswer: " + ("The reviewer does not know. " if answer.unknown else "") + answer.text),
        ]})
        job["source_context"][sid] = [c.model_dump(mode="json") for c in request.context]
        job["source_revisions"][sid] = prepared.revision + 1
        if answer.unknown:
            value = prepared.model_dump(mode="json")
            value.update(request=request.model_dump(mode="json"), revision=prepared.revision + 1)
            value["questions"] = [q for q in value["questions"] if q["id"] != answer.question_id]
            for p in value["predicates"]:
                if p["id"] == question.predicate_id:
                    p["status"] = "blocked"
            value["status"] = "partial_ready" if any(p["status"] == "ready" for p in value["predicates"]) else "needs_input" if value["questions"] else "failed"
            record["preparation"] = PreparationResult.model_validate(value).model_dump(mode="json")
        reset = {"verify:" + sid, "assemble", "support", "oppose", "arbiter"}
        if not answer.unknown:
            reset.add("prepare:" + sid)
        for stage in job["stages"]:
            if stage["id"] in reset:
                stage.update(status="pending", attempts=0, error_code=None)
                job["checkpoints"].pop(stage["id"], None)
        job["preparation_approved"] = False
        job["evidence_revision"] += 1
        repo._project_sources(job)
    elif kind == "focus":
        request = DiscussionRequest.model_validate({**job["request"], "suggest_focus": False, "facts_only": action.get("facts_only", False),
            "focus": DiscussionFocus.model_validate(action["focus"]).model_dump() if action.get("focus") else None})
        # Focus is never supplied as preparation context, so existing factual
        # fingerprints remain valid. Classification and all prose are invalidated.
        job["request"] = request.model_dump(mode="json")
        job["input_revision"] = digest(job["request"])
        prior_stages = {s["id"]: s for s in job["stages"]}
        job["stages"] = initial_stages(request)
        for stage in job["stages"]:
            if stage["id"].startswith("prepare:"):
                stage.update(prior_stages[stage["id"]])
        for name in list(job["checkpoints"]):
            if not name.startswith("prepare:"):
                del job["checkpoints"][name]
        for sid in [s.id for s in request.sources]:
            record = job["checkpoints"].get("prepare:" + sid)
            if record and "preparation" in record:
                record["input_revision"] = job["input_revision"]
                record["preparation"]["id"] = f"discussion:{job['job_id']}:{job['input_revision']}:{sid}"
        job["preparation_approved"] = False
        job["evidence_revision"] += 1
        repo._project_sources(job)
    else:
        raise JobError("INVALID_ACTION", 422)
    active = {k: v for k, v in ledger["active"].items() if k != job["job_id"]}
    if any(v["owner"] == owner for v in active.values()):
        raise JobError("USER_JOB_LIMIT", 429)
    if len(active) >= repo.settings.max_active_jobs:
        raise JobError("DISCUSSION_CAPACITY", 429)
    ledger["active"][job["job_id"]] = {"owner": owner, "deadline_at": job["deadline_at"]}
    job["actions"][key] = signature
    job.update(status="queued", error_code=None)
    job["outbox"] = {"pending": True, "generation": job["outbox"]["generation"] + 1, "sent_at": None}
    # A dispatch from before an answer/focus edit cannot run the new revision.
    from uuid import uuid4
    job["dispatch_token"] = uuid4().hex
    repo._schedule(job, now)
