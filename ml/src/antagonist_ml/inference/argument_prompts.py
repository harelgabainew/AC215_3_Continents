"""Bounded source-token extraction and directed relation choices for Jev.

Inference accepts source text. It never imports annotations, baseline outputs
or FRED observations.
"""

import re
from itertools import combinations

from antagonist_contracts.argument import Argument

VERSION = "argument-jev-1"
MODEL = "jev-1.14.0"
MAX_TOKENS = 240
MAX_CLAIMS = 6
MARKERS = [
    "not because",
    "as a result of",
    "On that basis",
    "I infer this from",
    "support the conclusion that",
    "supports the conclusion that",
    "premises for the conclusion that",
    "Combining those observations",
    "reason for concluding that",
    "in that event",
    "therefore",
    "consequently",
    "hence",
    "thus",
    "because",
    "caused",
    "causing",
    "imply",
    "implies",
    "although",
    "whereas",
    "but",
    "then",
    "if",
]


def choice(instructions, criteria):
    if not 1 <= len(criteria) <= 255:
        raise ValueError("Choice option limit")
    return dict(type="choice", instructions=instructions, criteria=criteria)


def tokens(text):
    return [
        dict(id=f"T{i}", text=m[0], start=m.start(), end=m.end())
        for i, m in enumerate(re.finditer(r"\w+(?:['’.-]\w+)*|[^\w\s]", text))
    ]


def base(text):
    return {
        "submitted_text": text,
        "task": "Extract what the speaker states and the relationships the speaker asserts. Never assess factual truth, causal validity or economic plausibility. Do not correct values or invent missing premises. A relation is not an extra atomic statement.",
    }


def count_request(text):
    return {
        "state": base(text),
        "questions": {
            "count": choice(
                "How many separate atomic economic propositions occur? Count hypothetical clauses and disjuncts, and separate claims in chains. A relation such as therefore/because is not an additional proposition. A date range such as January and June belongs to one proposition. Do not count discourse such as I infer this as another claim. Count repeated substantive mentions separately. More than six is overflow.",
                {
                    **{str(i): f"{i} atomic propositions" for i in range(7)},
                    "overflow": "More than six atomic propositions",
                },
            )
        },
    }


def span_request(text, count):
    ts = tokens(text)
    if len(ts) > MAX_TOKENS:
        raise ValueError("Token bound exceeded")
    q = {}
    options = {
        t["id"]: {
            "token": t["text"],
            "character_start": t["start"],
            "character_end": t["end"],
        }
        for t in ts
    }
    options["unresolved"] = "Cannot locate this boundary faithfully"
    for i in range(1, count + 1):
        prefix = f"Locate atomic proposition {i} of {count}, in SOURCE TEXT order. Return only its verbatim clause: include its subject, negation, quantities and its own dates. Exclude surrounding punctuation, quotation marks and connecting/discourse words such as if, then, therefore, because, either, and I infer this from the fact that. Shared leading dates outside all clauses stay in context. Infinitival clauses such as unemployment to rise are retained verbatim. "
        q[f"start_{i}"] = choice(prefix + "Which token STARTS this clause?", options)
        q[f"end_{i}"] = choice(
            prefix + "Which token is the LAST token of this clause, inclusive?", options
        )
    return {
        "state": {**base(text), "atomic_count": count, "source_tokens": ts},
        "questions": q,
    }


def picked(response, request):
    answers = response.get("answers", {})
    if set(answers) != set(request["questions"]):
        raise ValueError("Unexpected answer keys")
    result = {}
    for k, q in request["questions"].items():
        a = answers[k]
        p = a.get("probabilities", {})
        v = a.get("choice")
        if (
            a.get("type") != "choice"
            or v not in q["criteria"]
            or set(p) != set(q["criteria"])
        ):
            raise ValueError("Invalid choice shape")
        if (
            not all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1
                for x in p.values()
            )
            or abs(sum(p.values()) - 1) > 0.001
        ):
            raise ValueError("Invalid probabilities")
        if p[v] < max(p.values()) - 1e-9:
            raise ValueError("Non-argmax selection")
        result[k] = {"choice": v, "probability": p[v]}
    return result


def statements_from_spans(text, count, decisions):
    ts = {t["id"]: t for t in tokens(text)}
    statements = []
    end = 0
    for i in range(1, count + 1):
        a, b = decisions[f"start_{i}"]["choice"], decisions[f"end_{i}"]["choice"]
        if a not in ts or b not in ts:
            raise ValueError("Unresolved statement boundary")
        start, finish = ts[a]["start"], ts[b]["end"]
        if start < end or finish <= start:
            raise ValueError("Overlapping, reversed or duplicate statement spans")
        statements.append(
            dict(id=f"C{i}", text=text[start:finish], start=start, end=finish)
        )
        end = finish
    return statements


def marker_candidates(text):
    pattern = "|".join(re.escape(m) for m in sorted(MARKERS, key=len, reverse=True))
    return {
        f"M{i}": dict(text=m[0], start=m.start(), end=m.end())
        for i, m in enumerate(re.finditer(r"\b(?:" + pattern + r")\b", text, re.I))
    }


def attribute_request(text, statements, reference_date=None):
    q = {}
    ids = [s["id"] for s in statements]
    for s in statements:
        cid = s["id"]
        prefix = f"For proposition {cid}, quoted as {s['text']!r}, read its scope in the WHOLE submitted argument. "
        q[cid + "_mode"] = choice(
            prefix
            + "Is it asserted as actual, hypothetical inside an if/would clause, an alternative under either/or, or uncertain? An if antecedent and consequent are both hypothetical even when their verbs are past tense. An asserted prediction is asserted, not hypothetical merely because it concerns the future.",
            {
                "asserted": "Speaker asserts this proposition.",
                "hypothetical": "Conditional/counterfactual scope; not asserted as an actual event.",
                "alternative": "One disjunct; not individually asserted as actual.",
                "uncertain": "Assertion scope cannot be established.",
            },
        )
        q[cid + "_type"] = choice(
            prefix
            + (
                f"What kind of proposition is it? Future periods beyond reference date {reference_date} count as forecasts even when a conditional uses present tense."
                if reference_date is not None
                else "What kind of proposition is it? No reference date was supplied. Explicit future predictions count as forecasts; do not invent a calendar reference date. Choose unknown when temporal classification depends on that missing context."
            ),
            {
                "historical_numeric": "Historical/present economic numerical or directional statement.",
                "forecast": "Future economic prediction or scenario.",
                "non_quantitative": "Opinion or other non-numerical statement.",
                "unknown": "Cannot classify.",
            },
        )
        q[cid + "_negated"] = choice(
            prefix
            + "Is the proposition itself explicitly negated? did not rise means yes. fell/decreased is a positive assertion of a decrease, not logical negation. not because negates a relationship, not automatically either proposition.",
            {
                "yes": "Proposition is explicitly negated.",
                "no": "No explicit propositional negation.",
            },
        )
        refs = {
            "self": "Information is explicitly inside this clause.",
            "none": "Information is absent and cannot be inherited.",
            "argument": "Information is in a shared phrase outside the extracted clauses.",
            "unresolved": "Ambiguous reference.",
        }
        refs.update(
            {
                x[
                    "id"
                ]: f"Explicitly refers back to information in {x['id']}: {x['text']}"
                for x in statements
                if x["id"] != cid
            }
        )
        q[cid + "_dates"] = choice(
            prefix
            + "Where are the observation dates stated? same period/interval needs an explicit antecedent. Do not inherit another clause\u2019s dates merely because it is nearby or linked causally.",
            refs,
        )
        q[cid + "_subject"] = choice(
            prefix
            + "Where is the economic subject named? A pronoun such as It needs its antecedent. An explicit unemployment subject is self even if an event in another clause caused it.",
            refs,
        )
    subsets = {
        "none": "No disjunction of atomic propositions; and in a date range is not disjunction."
    }
    for n in range(2, len(ids) + 1):
        for group in combinations(ids, n):
            subsets["|".join(group)] = (
                f"These propositions form one either/or group: {list(group)}"
            )
    subsets["unresolved"] = (
        "More than one separate disjunction group or ambiguous grouping."
    )
    q["disjunction"] = choice(
        "Which propositions form the explicit disjunction in the original text? Choose none if no or/either alternative of propositions is stated. Do not confuse an AND conjunction with OR.",
        subsets,
    )
    q["coverage"] = choice(
        "Do the supplied clauses cover every atomic proposition in the submitted text without merging several propositions or losing substantive information? Shared context can remain outside clause spans. Do not use this answer as a truth verdict.",
        {
            "complete": "All atomic propositions have distinct faithful clauses.",
            "incomplete": "Missing, merged or incorrectly bounded propositions remain.",
            "uncertain": "Cannot establish coverage.",
        },
    )
    return {"state": {**base(text), "statements": statements}, "questions": q}


def link_request(text, statements, target):
    cid = target["id"]
    others = [s["id"] for s in statements if s["id"] != cid]
    kinds = {
        "inference": "offered as a reason to infer the conclusion, without an explicit causal mechanism",
        "causal": "claimed to cause or explain the conclusion event (because/caused/as a result)",
        "predictive": "offered as evidence for a forecast conclusion",
        "conditional": "antecedent(s) of an if/then or counterfactual condition whose consequent is the target",
        "contrast": "contrasted with the target, without claiming a cause or inference",
        "causal_denied": "explicitly DENIED as a cause (not because) of the target",
    }
    options = {
        "none": "No such incoming relation is asserted for this proposition.",
        "unresolved": "A relation exists but its premises/type are unclear or multiple independent premise groups feed this conclusion.",
    }
    for n in range(1, len(others) + 1):
        for group in combinations(others, n):
            for kind, meaning in kinds.items():
                if kind == "contrast" and (
                    len(group) != 1 or int(group[0][1:]) >= int(cid[1:])
                ):
                    continue
                options["|".join(group) + "__" + kind] = {
                    "premises": list(group),
                    "conclusion": cid,
                    "meaning": f"{list(group)} jointly {meaning}: {cid}",
                }
    markers = marker_candidates(text)
    return {
        "state": {**base(text), "statements": statements, "target_conclusion": cid},
        "questions": {
            "link": choice(
                f"Identify the incoming relationship the SPEAKER asserts for {cid}: {target['text']!r}. Choose premise IDs and type together. Source order does not determine inference direction. Q because P has P as premise/cause and Q as conclusion/effect. P therefore Q is an unspecified inference, not automatically causation. If P then Q is conditional, not two asserted facts. Mere adjacent statements or and do not imply reasoning. A joint premise group must be explicitly offered together; do not include unrelated neighboring propositions. For a chain use the immediate premise, not transitive closure. For contrast use the earlier clause as premise and the later clause as target. Never assess whether the inference is actually valid.",
                options,
            ),
            "marker": choice(
                f"Which exact source phrase expresses the incoming relation for {cid}? If there is no incoming relation select none. Select the occurrence connecting these particular clauses, not another link in a chain.",
                {
                    **markers,
                    "none": "No connective for this incoming relation.",
                    "unresolved": "The relation has no clear listed source connective.",
                },
            ),
        },
    }


def envelope(text, statements, attrs, link_answers, uncertainties, mode):
    nodes = []
    links = []
    markers = marker_candidates(text)
    disj = attrs["disjunction"]["choice"]
    disj = [] if disj in ("none", "unresolved") else disj.split("|")
    for s in statements:
        c = s["id"]
        nodes.append(
            {
                **s,
                "assertion_mode": attrs[c + "_mode"]["choice"],
                "statement_type": attrs[c + "_type"]["choice"],
                "negated": attrs[c + "_negated"]["choice"] == "yes",
                "date_context": attrs[c + "_dates"]["choice"],
                "subject_context": attrs[c + "_subject"]["choice"],
            }
        )
        answer = link_answers[c]["link"]["choice"]
        if answer in ("none", "unresolved"):
            if answer == "unresolved":
                uncertainties.append(c + ":unresolved incoming link")
            continue
        premises, kind = answer.split("__")
        premises = premises.split("|")
        marker = link_answers[c]["marker"]["choice"]
        if marker not in markers:
            uncertainties.append(c + ":missing connective provenance")
        links.append(
            dict(
                id=f"L{len(links) + 1}",
                premise_ids=premises,
                conclusion_id=c,
                premise_combination="any_of"
                if len(premises) > 1 and set(premises) == set(disj)
                else "all_of",
                relation="conditional"
                if kind == "conditional"
                else "contrast"
                if kind == "contrast"
                else "asserted_inference",
                inference_kind="causal"
                if kind in ("causal", "causal_denied")
                else "predictive"
                if kind == "predictive"
                else "unspecified",
                polarity="negative" if kind == "causal_denied" else "positive",
                connective=markers.get(marker),
            )
        )
    gaps = []
    cursor = 0
    for s in statements:
        if cursor < s["start"]:
            gaps.append(
                dict(text=text[cursor : s["start"]], start=cursor, end=s["start"])
            )
        cursor = s["end"]
    if cursor < len(text):
        gaps.append(dict(text=text[cursor:], start=cursor, end=len(text)))
    # Preserve every outside span; explicitly do not certify semantic completeness
    # from a model confidence alone. The scorer audits omissions against references.
    if attrs["coverage"]["choice"] != "complete":
        uncertainties.append("model flagged incomplete/uncertain clause coverage")
    if attrs["disjunction"]["choice"] == "unresolved":
        uncertainties.append("unresolved disjunction grouping")
    a = Argument(
        submitted_text=text,
        status="partial",
        statements=nodes,
        links=links,
        disjunction=disj,
        coverage={
            "model_assessment": attrs["coverage"]["choice"],
            "outside_statement_spans": gaps,
            "completeness_certified": False,
            "reason": "All source spans retained; semantic completeness requires evaluation/review.",
        },
        uncertainties=sorted(set(uncertainties)),
        provenance={"model": MODEL, "adapter": VERSION, "mode": mode},
    )
    return a.model_dump(mode="json")


def limited(text, reason, mode):
    return Argument(
        submitted_text=text,
        status="overflow",
        statements=[],
        links=[],
        disjunction=[],
        coverage={
            "completeness_certified": False,
            "unhandled_spans": [dict(text=text, start=0, end=len(text))],
            "reason": reason,
        },
        provenance={"model": MODEL, "adapter": VERSION, "mode": mode},
    ).model_dump(mode="json")
