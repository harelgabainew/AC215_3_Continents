"""Internal Phase 4 adapter to the shared preparation engine.

The authenticated parent workflow supplies the job snapshot, explicitly owned
context and its existing control. This adapter never opens a Claim session,
creates an allowance, fetches observations or invokes an agent. Wiring it into
Discussion stages awaits the durable waiting/budget work in step 4.2.
"""

from antagonist_contracts import TimeContext
from antagonist_contracts.discussion import DiscussionRequest
from antagonist_contracts.discussion_preparation import (
    DiscussionPreparationScope,
    DiscussionSourcePreparation,
)
from antagonist_contracts.preparation import PreparationRequest, PreparationResult

from ..orchestration.preparation import PreparationEngine


class DiscussionPreparationAdapter:
    def __init__(self, *, engine_factory=None):
        self.engine_factory = engine_factory or (
            lambda control: PreparationEngine(control=control, enabled=True)
        )

    def prepare(self, job, source_id, control, *, context=(), revision=0):
        """Prepare one complete source with the parent's cumulative control.

        Main-post/reply text is deliberately not inferred as source context.
        Revision is the server-owned preparation revision, separate from the
        immutable parent input revision and the job's processing checkpoints.
        """
        control.check()
        discussion = DiscussionRequest.model_validate(job["request"])
        source = next((s for s in discussion.sources if s.id == source_id), None)
        if source is None:
            raise ValueError("Preparation source is not in the parent discussion")
        frozen_time = TimeContext.model_validate(job["time_context"])
        request = PreparationRequest(
            source={"id": source.id, "text": source.text},
            context=list(context),
            reference_date=frozen_time.reference_date,
            time_zone=frozen_time.time_zone,
        )
        # Validate all authority fields before any provider work.
        scope = DiscussionPreparationScope(
            job_id=job["job_id"], input_revision=job["input_revision"], source=source,
        )
        if type(revision) is not int or revision < 0:
            raise ValueError("Use the server-owned nonnegative preparation revision")
        control.check()
        prepared = PreparationResult.model_validate(
            self.engine_factory(control).prepare(request)
        )
        control.check()
        if prepared.request != request:
            raise ValueError("Preparation changed or returned a stale source/context request")
        prepared = PreparationResult.model_validate({
            **prepared.model_dump(), "id": scope.preparation_id, "revision": revision,
        })
        return DiscussionSourcePreparation(**scope.model_dump(), preparation=prepared)
