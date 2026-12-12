"""Two sequential model calls, followed by the deterministic native compiler."""

from . import jev_questions as semantic
from .argument_context import reviewed_mentions
from .argument_prompts import choice, picked
from .confidence import minimum_probability
from .grounding_compiler import compile_frame, decode, eligibility


def ground(query, candidates, context, argument, node, resolved, call):
    request = semantic.build_request(
        query,
        [c.model_dump(mode="json") for c in candidates],
        reference_date=context.reference_date.isoformat(),
        time_zone=context.time_zone,
    )
    request["state"].update(
        reviewed_project_metric_conventions=reviewed_mentions(query),
        original_argument=argument["submitted_text"],
        focus_statement=node,
        explicit_context=resolved["source_context"],
    )
    for q in request["questions"].values():
        q["instructions"] = (
            "Populate ONLY the target claim in state.claim. Other clauses in original_argument are context, never additional operands or extra claims. Bracketed inherited context supplies explicitly linked source information for this same target; it is not a second assertion. "
            "Apply the project metric conventions in state.reviewed_project_metric_conventions ONLY if the FULL user definition matches: preserve country, population, frequency and other qualifiers. Bare inflation uses the specified CPI alternatives with yoy transformation; a CPI level is not inflation. A reviewed alternatives list means retain those unresolved readings together; do not arbitrarily pick one. Longer phrase matches supersede generic substrings. These conventions never license dropping extra qualifiers or substituting a subgroup with the general population. "
            + q["instructions"]
        )
    first_keys = {"scope", "metric0", "metric1", "period_count"} | {
        k for k in request["questions"] if k.startswith("extract_")
    }
    first = {
        "state": request["state"],
        "questions": {k: q for k, q in request["questions"].items() if k in first_keys},
    }
    a = call(first, "source")
    decisions = picked(a, first)
    selected = {
        k: {**d, "selected_option": first["questions"][k]["criteria"][d["choice"]]}
        for k, d in decisions.items()
    }
    second = {
        "state": {**request["state"], "resolved_source_selections": selected},
        "questions": {
            k: q for k, q in request["questions"].items() if k not in first_keys
        },
    }
    b = call(second, "calculation")
    role = picked(b, second).get("comparison_target")
    if role and role["probability"] < minimum_probability():
        q = choice(
            "Identify the TARGET operand described by higher/lower/unchanged, using the claim and resolved source periods. In rose/fell FROM A TO B, or rose/fell BETWEEN A AND B, the target is B (second mention). In A was lower/higher THAN B the target is A (first mention). For a cross-series comparison X below Y, the target is X (first metric). Equal comparisons may use either with consistent assembly. For a one-period threshold there is no comparison target.",
            {
                "p0": "First source-mentioned period/metric is the target.",
                "p1": "Second source-mentioned period/metric is the target.",
                "none": "No two-operand comparison or target unresolved.",
            },
        )
        if "range_bounds" in request["questions"]:
            q["instructions"] += (
                " For highest/lowest, the TARGET is the period carrying that description; "
                "the other period starts the interval. In 'in August, highest since May', "
                "August is the target (first mention). Keep source mention order."
            )
        check = {"state": second["state"], "questions": {"comparison_target": q}}
        correction = call(check, "role_check")
        picked(correction, check)
        b = {
            **b,
            "answers": {
                **b["answers"],
                "comparison_target": correction["answers"]["comparison_target"],
            },
        }
    frame = decode({"answers": {**a["answers"], **b["answers"]}}, request)
    compiled = compile_frame(frame, request)
    policy = eligibility(compiled, frame, request)
    return compiled, policy
