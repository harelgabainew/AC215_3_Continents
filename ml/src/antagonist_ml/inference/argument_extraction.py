"""Selected refined extraction protocol; no benchmark data or runtime variants."""

from antagonist_contracts.argument import Argument

from . import argument_prompts as v1
from .confidence import minimum_probability

MODEL = v1.MODEL
ADAPTER = "argument-v3-refined"
TRIM = ' \t\r\n.,;:"“”‘’'


def clean(text, nodes):
    for n in nodes:
        a, b = (n["start"], n["end"])
        while a < b and text[a] in TRIM:
            a += 1
        while b > a and text[b - 1] in TRIM:
            b -= 1
        if b <= a:
            raise ValueError("Empty source after boundary normalization")
        n.update(start=a, end=b, text=text[a:b])
    return nodes


def extract(text, call, *, context=None):
    arm = "refined"
    text = text.strip()
    uncertainties = []
    inapplicable_decisions = []

    def ask(request, tag, *, incoming_relation=False):
        decisions = v1.picked(call(request, tag), request)
        for key, decision in decisions.items():
            if decision["probability"] >= minimum_probability():
                continue
            # envelope() does not consume a marker when no incoming link exists.
            # Do not let that unused answer block an unrelated, explicit link.
            # An uncertain absence, or any actual link, still needs review.
            if (
                incoming_relation
                and key == "marker"
                and decisions["link"]["choice"] == "none"
                and decisions["link"]["probability"] >= minimum_probability()
            ):
                inapplicable_decisions.append(tag + ":" + key)
            else:
                uncertainties.append(tag + ":" + key)
        return decisions

    if len(text) > 8000 or len(v1.tokens(text)) > 240:
        return v1.limited(text, "Input exceeds bounded transport/token limit", "raw")
    if not text:
        count = "0"
    else:
        request = v1.count_request(text)
        request["questions"]["count"]["instructions"] += (
            " A question, request, greeting, bare series identifier or bare dates alone asserts no proposition: select 0. Count distinct predicates, not numbers, date endpoints or metrics inside one direct comparison. UNRATE above FEDFUNDS in June is ONE proposition. UNRATE rose and PAYEMS fell contains TWO. Do not invent a second assertion to fill a slot."
        )
        count = ask(request, "count")["count"]["choice"]
    if count == "overflow":
        return v1.limited(text, "Model reported more than six propositions", "raw")
    count = int(count)
    if not count:
        return Argument(
            submitted_text=text,
            status="no_claims",
            statements=[],
            links=[],
            disjunction=[],
            coverage={
                "completeness_certified": False,
                "reason": "No asserted or hypothetical economic proposition selected",
                "unhandled_text": text,
            },
            provenance={"model": MODEL, "adapter": arm},
        ).model_dump(mode="json")
    request = v1.span_request(text, count)
    for q in request["questions"].values():
        q["instructions"] += (
            " An explicit leading date attached to just this proposition belongs INSIDE its span (In June 2020, X rose). Keep a shared leading date outside only when it governs multiple propositions. Preserve missing subjects as references; do not copy words into the span."
        )
    decisions = ask(request, "spans")
    nodes = v1.statements_from_spans(text, count, decisions)
    clean(text, nodes)
    original = v1.attribute_request(
        text, nodes, reference_date=context.reference_date.isoformat() if context else None
    )
    attrs = {}
    for s in nodes:
        cid = s["id"]
        questions = {
            k: q for k, q in original["questions"].items() if k.startswith(cid + "_")
        }
        questions[cid + "_negated"] = v1.choice(
            f"Focus ONLY on this exact clause: {s['text']!r}. Does it contain an explicit denial of its predicate (did not rise, not above, never increased)? Preserve negation regardless of whether the clause is hypothetical or an OR alternative. A decline/fall is not logical negation. Negation of a connector (not because) outside this clause does not negate the clause.",
            {
                "yes": "Explicit denial: the clause says the predicate is NOT true.",
                "no": "Affirmative predicate: no explicit denial within this clause.",
            },
        )
        questions[cid + "_subject"]["instructions"] += (
            " If this exact clause starts with a verb and omits its subject, inherit the explicit subject of the preceding coordinated clause; select that clause ID, not self. A subject named only in a different clause is never self."
        )
        attrs.update(
            ask(
                {
                    "state": {**original["state"], "focus_statement": s},
                    "questions": questions,
                },
                "attributes_" + cid,
            )
        )
    attrs.update(
        ask(
            {
                "state": original["state"],
                "questions": {
                    k: q
                    for k, q in original["questions"].items()
                    if k in ("coverage", "disjunction")
                },
            },
            "groups",
        )
    )
    links = {}
    for s in nodes:
        cid = s["id"]
        request = v1.link_request(text, nodes, s)
        request["state"]["selected_attributes"] = attrs
        request["questions"]["link"]["instructions"] += (
            " For P or Q; either supports R, both P and Q form the disjunctive premise group. Generic therefore/consequently/reason for concluding describes inference, not causation. A reason to BELIEVE a proposition is not necessarily a CAUSE of the economic event. If the target is a future forecast and the connection is evidential support, choose predictive. Referencing earlier dates (same period) without an explicit argumentative connector is NOT contrast or support. Contrast is only when the text explicitly contrasts the two propositions, not whenever directions differ."
        )
        links[cid] = ask(request, "joint_relation_" + cid, incoming_relation=True)
    result = v1.envelope(text, nodes, attrs, links, uncertainties, "raw")
    result["provenance"]["adapter"] = ADAPTER
    result["provenance"]["inapplicable_decisions"] = inapplicable_decisions
    return result
