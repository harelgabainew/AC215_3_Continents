# Discussion input limits and classification checks.
"""Discussion classification: input bounds, span selection and replay validation.

Offline and deterministic. A scripted fake stands in for the model transport and
always returns structurally valid answers unless a test deliberately corrupts
them; no inference is simulated. Behaviour already pinned by
test_discussion_domain.py (emoji source, root target_kind) is not repeated.
"""

from copy import deepcopy

import pytest

from antagonist_ml.inference.argument_prompts import tokens
from antagonist_ml.inference.discussion_classification import (
    MAX_COMMENTS,
    VERSION,
    _decode_spans,
    _exact,
    _selected_spans,
    _validate_decisions,
    attributes_request,
    classification_request,
    classify,
    classify_source,
    spans_request,
    validate_input,
    validate_output,
)

CONTENT_TYPES = ("argument", "factual_assertion", "opinion", "question", "reaction")
C1_TEXT = "Jobs rose, and prices fell."
C2_TEXT = 'Bob said "prices fell" but I disagree.'


def discussion():
    return {
        "main_post": {"id": "post", "author": "Ann", "text": "Jobs rose in May 2020."},
        "comments": [
            {"id": "c1", "author": "Bob", "text": C1_TEXT},
            {"id": "c2", "author": "Cy", "text": C2_TEXT, "reply_to": "c1"},
        ],
        "reference_date": "2026-11-21",
        "time_zone": "UTC",
    }


def tid(text, word):
    """Token ID of the first token whose text is exactly ``word``."""
    return next(t["id"] for t in tokens(text) if t["text"] == word)


def answers_for(request, picks, split=None):
    """Valid one-hot answers; ``split`` maps key -> (other_choice, p_selected)."""
    out = {}
    for key, question in request["questions"].items():
        selected = picks[key]
        assert selected in question["criteria"], (key, selected)
        probabilities = {name: float(name == selected) for name in question["criteria"]}
        if split and key in split:
            other, p_selected = split[key]
            probabilities = {name: 0.0 for name in question["criteria"]}
            probabilities[selected] = p_selected
            probabilities[other] = round(1 - p_selected, 9)
        out[key] = {"type": "choice", "choice": selected, "probabilities": probabilities}
    return {"answers": out}


def classification_picks(**overrides):
    picks = {"stance": "supports", "relevance": "relevant", "count": "0", "inflammatory": "none",
             "target_kind": "descriptive", **{f"type_{t}": "no" for t in CONTENT_TYPES}}
    picks.update(overrides)
    return picks


class Script:
    """Scripted model: per-label picks layered over neutral classification defaults."""

    def __init__(self, plan=None, split=None):
        self.plan, self.split, self.labels = plan or {}, split or {}, []

    def __call__(self, request, label):
        self.labels.append(label)
        _, stage = label.split(":")
        picks = self.plan.get(label, {})
        if stage == "classification":
            picks = classification_picks(**picks)
        return answers_for(request, picks, self.split.get(label))


C1_PLAN = {
    "c1:classification": {"count": "2"},
    "c1:spans": {"start_1": "T0", "end_1": "T2", "start_2": tid(C1_TEXT, "prices"), "end_2": tid(C1_TEXT, "fell")},
    "c1:attributes": {"owner_1": "self", "endorsement_1": "asserted", "stance_1": "supports",
                      "owner_2": "self", "endorsement_2": "asserted", "stance_2": "neutral"},
}
C2_PLAN = {
    "c2:classification": {"count": "1"},
    "c2:spans": {"start_1": tid(C2_TEXT, "prices"), "end_1": tid(C2_TEXT, "fell")},
    "c2:attributes": {"owner_1": "source_c1", "endorsement_1": "rejected", "stance_1": "supports"},
}


def full_plan():
    return {**C1_PLAN, **C2_PLAN}


@pytest.fixture
def replay():
    """A valid classify() result for the shared discussion, to corrupt per test."""
    d = discussion()
    return d, classify(d, Script(full_plan()))


# ---------------------------------------------------------------- validate_input


def test_valid_discussion_passes_including_explicit_null_root_reply_and_token_boundary():
    d = discussion()
    d["main_post"]["reply_to"] = None
    validate_input(d)
    # Exactly 600 tokens in total is allowed (three 200-token sources); 601 is not.
    big = {"main_post": {"id": "a", "author": "A", "text": "w " * 200},
           "comments": [{"id": "b", "author": "B", "text": "w " * 200},
                        {"id": "c", "author": "C", "text": "w " * 200}],
           "reference_date": "2026-11-21", "time_zone": "UTC"}
    validate_input(big)
    big["comments"][1]["text"] = "w " * 201
    with pytest.raises(ValueError, match="Discussion token bound exceeded"):
        validate_input(big)


def one_source(**fields):
    d = discussion()
    d["main_post"] = {"id": "post", "author": "Ann", "text": "Jobs rose.", **fields}
    d["comments"] = []
    return d


@pytest.mark.parametrize("fields,message", [
    ({"author": "a" * 100}, None),
    ({"author": "a" * 101}, "author label"),
    ({"text": "a" * 8000}, None),  # one long word: within the character bound and one token
    ({"text": "a" * 8001}, "source text"),
    ({"text": "w " * 240}, None),
    ({"text": "w " * 241}, "Source token bound exceeded"),
    ({"id": "a" * 64}, None),
    ({"id": "a" * 65}, "unique safe identifiers"),
], ids=["author-100", "author-101", "text-8000", "text-8001", "tokens-240", "tokens-241", "id-64", "id-65"])
def test_length_bounds_are_inclusive(fields, message):
    d = one_source(**fields)
    if message is None:
        validate_input(d)
    else:
        with pytest.raises(ValueError, match=message):
            validate_input(d)


def test_classify_source_validates_the_discussion_before_asking_the_model():
    d = discussion()
    d["time_zone"] = "Nowhere/Land"
    script = Script(full_plan())
    with pytest.raises(ValueError, match="Unknown IANA time zone"):
        classify_source(d, 1, script)
    assert script.labels == []


def mutate(path, value):
    def apply(d):
        target = d
        for step in path[:-1]:
            target = target[step]
        if value is DELETE:
            del target[path[-1]]
        else:
            target[path[-1]] = value
        return d
    return apply


DELETE = object()
BAD_INPUTS = [
    ("not a dict", lambda d: [d], "requires only main_post"),
    ("missing key", mutate(["time_zone"], DELETE), "requires only main_post"),
    ("extra key", mutate(["note"], "x"), "requires only main_post"),
    ("comments not list", mutate(["comments"], "nope"), "comment bound exceeded or malformed"),
    ("too many comments", lambda d: {**d, "comments": [
        {"id": f"c{i}", "author": "A", "text": "hi"} for i in range(MAX_COMMENTS + 1)]},
     "comment bound exceeded or malformed"),
    ("date not str", mutate(["reference_date"], 20261121), "ISO calendar date"),
    ("date wrong shape", mutate(["reference_date"], "2026-1-5"), "ISO calendar date"),
    ("date with time", mutate(["reference_date"], "2026-11-21T00:00"), "ISO calendar date"),
    ("impossible date", mutate(["reference_date"], "2026-02-30"), "out of range"),
    ("zone empty", mutate(["time_zone"], ""), "IANA zone name"),
    ("zone not str", mutate(["time_zone"], 3), "IANA zone name"),
    ("zone unknown", mutate(["time_zone"], "Mars/Olympus"), "Unknown IANA time zone"),
    ("zone path traversal", mutate(["time_zone"], "../UTC"), "Unknown IANA time zone"),
    ("source not dict", mutate(["comments", 0], "text"), "Source fields must be"),
    ("source missing text", mutate(["comments", 0, "text"], DELETE), "Source fields must be"),
    ("source extra field", mutate(["comments", 0, "score"], 1), "Source fields must be"),
    ("id not str", mutate(["comments", 0, "id"], 7), "unique safe identifiers"),
    ("id starts with digit", mutate(["comments", 0, "id"], "1c"), "unique safe identifiers"),
    ("id has space", mutate(["comments", 0, "id"], "c 1"), "unique safe identifiers"),
    ("id too long", mutate(["comments", 0, "id"], "a" * 65), "unique safe identifiers"),
    ("id duplicates root", mutate(["comments", 0, "id"], "post"), "unique safe identifiers"),
    ("id reserved external", mutate(["comments", 0, "id"], "external"), "unique safe identifiers"),
    ("id reserved unknown", mutate(["comments", 0, "id"], "unknown"), "unique safe identifiers"),
    ("author blank", mutate(["comments", 0, "author"], "  "), "author label"),
    ("author overlong", mutate(["comments", 0, "author"], "a" * 101), "author label"),
    ("author not str", mutate(["main_post", "author"], None), "author label"),
    ("text blank", mutate(["comments", 0, "text"], " \n"), "source text"),
    ("text not str", mutate(["comments", 0, "text"], ["x"]), "source text"),
    ("text overlong chars", mutate(["comments", 0, "text"], "a" * 8001), "source text"),
    ("text too many tokens", mutate(["comments", 0, "text"], "w " * 241), "Source token bound exceeded"),
    ("root replies", mutate(["main_post", "reply_to"], "post"), "Main post cannot reply"),
    ("reply to unknown", mutate(["comments", 0, "reply_to"], "ghost"), "existing earlier source"),
    ("reply to itself", mutate(["comments", 0, "reply_to"], "c1"), "existing earlier source"),
    ("reply to later source", mutate(["comments", 0, "reply_to"], "c2"), "existing earlier source"),
    ("reply target not str", mutate(["comments", 1, "reply_to"], 1), "existing earlier source"),
    ("reply target null", mutate(["comments", 1, "reply_to"], None), "existing earlier source"),
    ("total tokens", lambda d: {**d, "comments": [
        {"id": f"c{i}", "author": "A", "text": "w " * 160} for i in range(4)]},
     "Discussion token bound exceeded"),
]


@pytest.mark.parametrize("name,corrupt,message", BAD_INPUTS, ids=[b[0] for b in BAD_INPUTS])
def test_validate_input_rejects(name, corrupt, message):
    with pytest.raises(ValueError, match=message):
        validate_input(corrupt(discussion()))


def test_classify_validates_before_any_model_call():
    d = discussion()
    d["comments"][0]["reply_to"] = "ghost"
    script = Script(full_plan())
    with pytest.raises(ValueError, match="existing earlier source"):
        classify(d, script)
    assert script.labels == []


# ------------------------------------------------------------------ span helpers


@pytest.mark.parametrize("first,last,expected", [
    ("T0", "T2", "Jobs rose"),  # trailing comma is trimmed
    ("T1", "T6", "rose, and prices fell"),  # sentence period is trimmed, inner punctuation kept
])
def test_decode_spans_trims_boundary_punctuation(first, last, expected):
    spans = _decode_spans(C1_TEXT, 1, {"start_1": {"choice": first}, "end_1": {"choice": last}})
    assert spans == [{"text": expected, "start": C1_TEXT.index(expected), "end": C1_TEXT.index(expected) + len(expected)}]


@pytest.mark.parametrize("starts,ends,message", [
    (["unresolved"], ["T1"], "Unresolved source boundary"),
    (["T0"], ["T99"], "Unresolved source boundary"),
    (["T4"], ["T1"], "Overlapping, reversed or empty"),  # reversed
    (["T6"], ["T6"], "Overlapping, reversed or empty"),  # only a period: empty after trim
    (["T0", "T1"], ["T1", "T5"], "Overlapping, reversed or empty"),  # second starts inside the first
])
def test_decode_spans_rejects_unusable_boundaries(starts, ends, message):
    decisions = {}
    for number, (a, b) in enumerate(zip(starts, ends, strict=True), 1):
        decisions[f"start_{number}"], decisions[f"end_{number}"] = {"choice": a}, {"choice": b}
    with pytest.raises(ValueError, match=message):
        _decode_spans(C1_TEXT, len(starts), decisions)


@pytest.mark.parametrize("text,expected", [
    ('"Jobs rose".', "Jobs rose"),
    ("\u201cJobs rose\u201d;", "Jobs rose"),
    ("\u2018Jobs rose\u2019:", "Jobs rose"),
    (";: Jobs rose ;", "Jobs rose"),
    ('Jobs "rose" fast.', 'Jobs "rose" fast'),  # only outer punctuation is trimmed
    ("Jobs rose, then fell.", "Jobs rose, then fell"),
])
def test_span_trimming_strips_outer_quotes_and_punctuation_only(text, expected):
    ts = tokens(text)
    decisions = slots((ts[0]["id"], ts[-1]["id"]))
    (span,) = _decode_spans(text, 1, decisions)
    assert span["text"] == expected == text[span["start"]:span["end"]]
    spans, audit, uncertainties = _selected_spans(text, 1, decisions)
    assert spans == [span] and audit["retained_slots"] == [1] and uncertainties == []


def slots(*pairs):
    decisions = {}
    for number, (a, b) in enumerate(pairs, 1):
        decisions[f"start_{number}"], decisions[f"end_{number}"] = {"choice": a}, {"choice": b}
    return decisions


def test_selected_spans_keeps_valid_peers_and_flags_each_bad_slot_separately():
    pairs = [("T0", "T1"),  # retained: "Jobs rose"
             ("unresolved", "T3"),  # unresolved boundary
             ("T6", "T6"),  # only the sentence period -> empty after trimming
             ("T0", "T1"),  # exact duplicate of slot 1
             ("T1", "T3"),  # starts before the previous retained span ended
             ("T4", "T5")]  # retained again: "prices fell"
    spans, audit, uncertainties = _selected_spans(C1_TEXT, 6, slots(*pairs))
    assert [s["text"] for s in spans] == ["Jobs rose", "prices fell"]
    assert [(p["slot"], p["status"]) for p in audit["proposals"]] == [
        (1, "retained"), (2, "unresolved"), (3, "invalid_boundary"),
        (4, "exact_duplicate"), (5, "overlap_or_out_of_order"), (6, "retained")]
    assert audit["retained_slots"] == [1, 6]
    # A rejected duplicate keeps its span for the audit trail but is not retained.
    assert audit["proposals"][3]["span"]["text"] == "Jobs rose"
    assert audit["proposals"][1]["span"] is None
    assert uncertainties == [
        {"field": "spans:slot_2", "reason": "unresolved_source_span"},
        {"field": "spans:slot_3", "reason": "invalid_source_boundary"},
        {"field": "spans:slot_4", "reason": "duplicate_source_span"},
        {"field": "spans:slot_5", "reason": "overlap_or_out_of_order_source_span"},
        {"field": "claims", "reason": "initial_count_retained_mismatch", "initial_count": 6, "retained_count": 2},
    ]


def test_selected_spans_clean_selection_has_no_uncertainty():
    spans, audit, uncertainties = _selected_spans(C1_TEXT, 2, slots(("T0", "T1"), ("T4", "T5")))
    assert [s["text"] for s in spans] == ["Jobs rose", "prices fell"]
    assert audit["retained_slots"] == [1, 2] and uncertainties == []


def test_reversed_token_boundaries_are_an_invalid_boundary_not_a_crash():
    spans, audit, _ = _selected_spans(C1_TEXT, 1, slots(("T4", "T1")))
    assert spans == [] and audit["proposals"][0]["status"] == "invalid_boundary"


# -------------------------------------------------------------- decision records


def classification_request_and_decisions(index=1):
    d = discussion()
    request = classification_request(d, index)
    return d, request, {k: {"choice": next(iter(q["criteria"])), "probability": 1.0}
                        for k, q in request["questions"].items()}


def test_validate_decisions_accepts_exact_records_and_boundary_probabilities():
    _, request, decisions = classification_request_and_decisions()
    _validate_decisions(request, decisions)
    for edge in (0, 1, 0.0, 1.0):
        decisions["stance"]["probability"] = edge
        _validate_decisions(request, decisions)


@pytest.mark.parametrize("corrupt,message", [
    (lambda s: None, "decision keys do not match"),
    (lambda s: [s], "decision keys do not match"),
    (lambda s: {k: v for k, v in s.items() if k != "stance"}, "decision keys do not match"),
    (lambda s: {**s, "bonus": {"choice": "x", "probability": 1}}, "decision keys do not match"),
    (lambda s: {**s, "stance": "supports"}, "Malformed selected decision"),
    (lambda s: {**s, "stance": {"choice": "supports"}}, "Malformed selected decision"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": 1, "extra": 0}}, "Malformed selected decision"),
    (lambda s: {**s, "stance": {"choice": "agrees", "probability": 1}}, "outside request criteria"),
    (lambda s: {**s, "stance": {"choice": ["supports"], "probability": 1}}, "outside request criteria"),
    (lambda s: {**s, "stance": {"choice": None, "probability": 1}}, "outside request criteria"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": True}}, "Invalid selected probability"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": "1"}}, "Invalid selected probability"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": None}}, "Invalid selected probability"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": float("nan")}}, "Invalid selected probability"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": float("inf")}}, "Invalid selected probability"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": 1.01}}, "Invalid selected probability"),
    (lambda s: {**s, "stance": {"choice": "supports", "probability": -0.01}}, "Invalid selected probability"),
])
def test_validate_decisions_rejects_malformed_records(corrupt, message):
    _, request, decisions = classification_request_and_decisions()
    with pytest.raises(ValueError, match=message):
        _validate_decisions(request, corrupt(deepcopy(decisions)))


# ------------------------------------------------------------------ classify flow


def test_classify_compiles_spans_owners_and_quoted_source_ids():
    d = discussion()
    script = Script(full_plan())
    result = classify(d, script)
    assert script.labels == ["post:classification", "c1:classification", "c1:spans", "c1:attributes",
                             "c2:classification", "c2:spans", "c2:attributes"]
    assert (result["status"], result["protocol_version"], result["uncertainties"]) == ("complete", VERSION, [])
    post, c1, c2 = result["items"]
    assert (post["reply_to"], c1["reply_to"], c2["reply_to"]) == (None, "post", "c1")
    assert post["target_kind"] == "descriptive" and c1["target_kind"] == "unclear"
    assert [(c["id"], c["text"], c["attribution"], c["attributed_source_id"]) for c in c1["claims"]] == [
        ("c1:C1", "Jobs rose", "self", "c1"), ("c1:C2", "prices fell", "self", "c1")]
    (claim,) = c2["claims"]
    start = C2_TEXT.index("prices fell")
    assert (claim["text"], claim["start"], claim["end"]) == ("prices fell", start, start + len("prices fell"))
    assert (claim["attribution"], claim["attributed_source_id"]) == ("quoted_other", "c1")
    assert (claim["endorsement"], claim["stance"]) == ("rejected", "supports")
    assert c2["span_selection"]["retained_slots"] == [1] and c2["uncertainties"] == []


@pytest.mark.parametrize("owner,attribution,source_id", [
    ("self", "self", "c2"),
    ("unknown", "unclear", "unknown"),
    ("external", "quoted_other", "external"),
    ("source_post", "quoted_other", "post"),
])
def test_owner_choices_map_to_attribution_and_source(owner, attribution, source_id):
    plan = {**C2_PLAN, "c2:attributes": {**C2_PLAN["c2:attributes"], "owner_1": owner}}
    item = classify_source(discussion(), 2, Script(plan))
    (claim,) = item["claims"]
    assert (claim["attribution"], claim["attributed_source_id"]) == (attribution, source_id)
    flagged = [u for u in item["uncertainties"] if u["field"] == "c2:C1:attribution"]
    assert flagged == ([{"field": "c2:C1:attribution", "reason": "model_selected_unclear"}] if owner == "unknown" else [])
    assert item["status"] == ("partial" if owner == "unknown" else "complete")


@pytest.mark.parametrize("code,present", [("none", False), ("insult", True), ("threat", True), ("unclear", None)])
def test_inflammatory_choice_controls_flag_and_whole_source_reason(code, present):
    plan = {"c1:classification": {"inflammatory": code}}
    item = classify_source(discussion(), 1, Script(plan))
    assert item["inflammatory_present"] is present
    if code == "none":
        assert item["inflammatory_reason"] is None
    else:
        # Note: an "unclear" model answer still records a whole-source reason with code "unclear".
        assert item["inflammatory_reason"] == {"code": code, "source_id": "c1", "text": C1_TEXT, "start": 0,
                                               "end": len(C1_TEXT), "scope": "whole_source_coarse"}
    flagged = {"field": "inflammatory_present", "reason": "model_selected_unclear"} in item["uncertainties"]
    assert flagged is (code == "unclear")


def test_unclear_stance_relevance_and_overflow_are_recorded_without_spans():
    plan = {"c1:classification": {"stance": "unclear", "relevance": "unclear", "count": "overflow",
                                  "type_opinion": "yes", "type_reaction": "yes"}}
    script = Script(plan)
    item = classify_source(discussion(), 1, script)
    assert script.labels == ["c1:classification"]  # overflow never asks for spans
    assert item["status"] == "partial" and item["claims"] == [] and item["span_selection"] is None
    assert item["content_types"] == ["opinion", "reaction"]  # canonical order, only the "yes" labels
    assert item["uncertainties"] == [
        {"field": "stance", "reason": "model_selected_unclear"},
        {"field": "relevance", "reason": "model_selected_unclear"},
        {"field": "claims", "reason": "claim_count_overflow"},
    ]


def test_low_probability_choices_make_item_partial_with_exact_record():
    split = {"c1:classification": {"stance": ("neutral", 0.5)}}
    item = classify_source(discussion(), 1, Script({"c1:classification": {"stance": "supports"}}, split))
    assert item["stance"] == "supports" and item["status"] == "partial"
    assert item["uncertainties"] == [
        {"field": "classification:stance", "reason": "low_selected_probability", "probability": 0.5}]


def test_probability_at_threshold_is_not_low():
    split = {"c1:classification": {"stance": ("neutral", 0.65)}}
    item = classify_source(discussion(), 1, Script({}, split))
    assert item["uncertainties"] == [] and item["status"] == "complete"


def test_all_slots_unresolved_skips_attributes_and_reports_both_reasons():
    plan = {"c1:classification": {"count": "1"}, "c1:spans": {"start_1": "unresolved", "end_1": "unresolved"}}
    script = Script(plan)
    item = classify_source(discussion(), 1, script)
    assert script.labels == ["c1:classification", "c1:spans"]
    assert item["claims"] == [] and item["status"] == "partial"
    assert [u["reason"] for u in item["uncertainties"]] == ["unresolved_source_span", "initial_count_retained_mismatch"]
    assert set(item["decisions"]) == {"classification", "spans"}


@pytest.mark.parametrize("field,key", [("endorsement", "endorsement_1"), ("stance", "stance_1")])
def test_unclear_claim_fields_are_flagged_individually(field, key):
    plan = {**C2_PLAN, "c2:attributes": {**C2_PLAN["c2:attributes"], key: "unclear"}}
    item = classify_source(discussion(), 2, Script(plan))
    (claim,) = item["claims"]
    assert claim[field] == "unclear"
    assert item["uncertainties"] == [{"field": f"c2:C1:{field}", "reason": "model_selected_unclear"}]
    assert item["status"] == "partial"
    # the other claim fields are unaffected
    assert (claim["attribution"], claim["attributed_source_id"]) == ("quoted_other", "c1")


def test_partial_item_makes_whole_discussion_partial():
    plan = {**full_plan(), "c2:attributes": {**C2_PLAN["c2:attributes"], "owner_1": "unknown"}}
    assert classify(discussion(), Script(plan))["status"] == "partial"


@pytest.mark.parametrize("corrupt,message", [
    (lambda r: {**r, "answers": {k: v for k, v in r["answers"].items() if k != "stance"}}, "Unexpected answer keys"),
    (lambda r: {"answers": {**r["answers"], "stance": {**r["answers"]["stance"], "choice": "agrees"}}}, "Invalid choice shape"),
    (lambda r: {"answers": {**r["answers"], "stance": {**r["answers"]["stance"], "type": "text"}}}, "Invalid choice shape"),
    (lambda r: {"answers": {**r["answers"], "stance": {**r["answers"]["stance"], "probabilities": {
        **r["answers"]["stance"]["probabilities"], "supports": 0.5}}}}, "Invalid probabilities"),
    (lambda r: {"answers": {**r["answers"], "stance": {**r["answers"]["stance"], "choice": "refutes"}}}, "Non-argmax selection"),
])
def test_malformed_model_answers_abort_classification(corrupt, message):
    script = Script({"c1:classification": {"stance": "supports"}})

    def call(request, label):
        return corrupt(script(request, label))

    with pytest.raises(ValueError, match=message):
        classify_source(discussion(), 1, call)


def test_spans_stage_answers_are_validated_too():
    base = Script({**C1_PLAN})

    def call(request, label):
        response = base(request, label)
        if label == "c1:spans":
            del response["answers"]["end_2"]
        return response

    with pytest.raises(ValueError, match="Unexpected answer keys"):
        classify_source(discussion(), 1, call)


@pytest.mark.parametrize("index,prior,reply_to", [(0, [], None), (1, ["post"], "post"), (2, ["post", "c1"], "c1")])
def test_request_state_carries_only_earlier_sources(index, prior, reply_to):
    d = discussion()
    claims = [{"text": "Jobs rose", "start": 0, "end": 9}]
    for state in (classification_request(d, index)["state"], spans_request(d, index, 1)["state"],
                  attributes_request(d, index, claims)["state"]):
        assert [s["id"] for s in state["prior_sources"]] == prior
        assert state["focus_source"]["id"] == ["post", "c1", "c2"][index]
        assert state["main_target"]["id"] == "post"
        assert state["reply_to"] == reply_to


def test_request_builders_expose_one_start_end_pair_per_slot_and_prior_sources_only():
    d = discussion()
    spans = spans_request(d, 1, 3)
    assert sorted(spans["questions"]) == ["end_1", "end_2", "end_3", "start_1", "start_2", "start_3"]
    assert spans["questions"]["start_1"]["criteria"]["unresolved"] == "No faithful boundary can be selected"
    claims = [{"text": "Jobs rose", "start": 0, "end": 9}]
    owners = attributes_request(d, 2, claims)["questions"]["owner_1"]["criteria"]
    assert sorted(owners) == ["external", "self", "source_c1", "source_post", "unknown"]
    first_owners = attributes_request(d, 1, claims)["questions"]["owner_1"]["criteria"]
    assert "source_c2" not in first_owners and "source_c1" not in first_owners


# ----------------------------------------------------------- _compile_item errors


@pytest.mark.parametrize("decisions,message", [
    (None, "Missing classification decision record"),
    ([], "Missing classification decision record"),
    ({}, "Missing classification decision record"),
    ({"spans": {}}, "Missing classification decision record"),
])
def test_compile_requires_a_classification_record(decisions, message):
    d = discussion()
    result = classify(d, Script(full_plan()))
    result["items"][1]["decisions"] = decisions
    with pytest.raises(ValueError, match=message):
        validate_output(d, result)


def corrupt_decisions(replay_pair, item_index, edit):
    d, result = deepcopy(replay_pair)
    edit(result["items"][item_index]["decisions"])
    return d, result


@pytest.mark.parametrize("edit,message", [
    (lambda dec: dec.pop("spans"), "decision keys do not match"),
    (lambda dec: dec.pop("attributes"), "decision keys do not match"),
    (lambda dec: dec["classification"].pop("inflammatory"), "decision keys do not match"),
    (lambda dec: dec["spans"].update(end_2={"choice": "T99", "probability": 1.0}), "outside request criteria"),
    (lambda dec: dec["attributes"].update(owner_1={"choice": "source_c2", "probability": 1.0}), "outside request criteria"),
    (lambda dec: dec["classification"]["stance"].update(probability=2), "Invalid selected probability"),
    (lambda dec: dec["classification"]["count"].update(choice="1"), "decision keys do not match"),
    (lambda dec: dec.update(extra={}), "Decision stages do not match"),
])
def test_replay_rejects_inconsistent_decision_records(replay, edit, message):
    d, result = corrupt_decisions(replay, 1, edit)
    with pytest.raises(ValueError, match=message):
        validate_output(d, result)


def test_count_zero_with_spans_stage_recorded_is_inconsistent(replay):
    d, result = corrupt_decisions(replay, 0, lambda dec: dec.update(spans={}))
    with pytest.raises(ValueError, match="Decision stages do not match"):
        validate_output(d, result)


def test_attributes_stage_without_retained_spans_is_inconsistent():
    d = discussion()
    plan = {"c1:classification": {"count": "1"}, "c1:spans": {"start_1": "unresolved", "end_1": "unresolved"}}
    result = classify(d, Script(plan))
    result["items"][1]["decisions"]["attributes"] = {}
    with pytest.raises(ValueError, match="Decision stages do not match"):
        validate_output(d, result)


# ---------------------------------------------------------------- validate_output


@pytest.mark.parametrize("corrupt,message", [
    (lambda r: None, "Malformed discussion result"),
    (lambda r: [r], "Malformed discussion result"),
    (lambda r: {k: v for k, v in r.items() if k != "items"}, "Malformed discussion result"),
    (lambda r: {**r, "extra": 1}, "Malformed discussion result"),
    (lambda r: {**r, "protocol_version": "discussion-live-v0"}, "Unexpected protocol"),
    (lambda r: {**r, "uncertainties": [{"field": "x", "reason": "y"}]}, "Unexpected protocol"),
    (lambda r: {**r, "items": "none"}, "exactly one result"),
    (lambda r: {**r, "items": r["items"][:2]}, "exactly one result"),
    (lambda r: {**r, "items": [*r["items"], r["items"][0]]}, "exactly one result"),
    (lambda r: {**r, "items": [r["items"][0], "x", r["items"][2]]}, "Malformed source result"),
    (lambda r: {**r, "status": "partial"}, "status differs"),
])
def test_validate_output_rejects_malformed_envelopes(replay, corrupt, message):
    d, result = replay
    with pytest.raises(ValueError, match=message):
        validate_output(d, corrupt(deepcopy(result)))


def test_status_complete_is_rejected_when_an_item_is_partial():
    d = discussion()
    plan = {"c1:classification": {"stance": "unclear"}}
    result = classify(d, Script(plan))
    assert result["status"] == "partial"
    result["status"] = "complete"
    with pytest.raises(ValueError, match="Discussion status differs"):
        validate_output(d, result)


def test_item_order_is_bound_to_source_order(replay):
    d, result = replay
    result["items"][1], result["items"][2] = result["items"][2], result["items"][1]
    # c2's attribute choices name source_c1, which is not an earlier source of c1 once swapped.
    with pytest.raises(ValueError, match="outside request criteria"):
        validate_output(d, result)


@pytest.mark.parametrize("edit", [
    lambda item: item["claims"][0].update(text="Jobs fell"),  # span text not what the tokens select
    lambda item: item["claims"][0].update(start=1),
    lambda item: item["claims"][0].update(attributed_source_id="post"),
    lambda item: item["claims"].pop(),
    lambda item: item.update(stance="refutes"),
    lambda item: item.update(status="partial"),
    lambda item: item.update(text=item["text"] + "!"),
    lambda item: item.update(uncertainties=[{"field": "stance", "reason": "model_selected_unclear"}]),
    lambda item: item.update(content_types=["reaction"]),
    lambda item: item.update(inflammatory_present=True),
    lambda item: item.update(inflammatory_present=0),  # == False, but not the same type
    lambda item: item.update(span_selection=None),
    lambda item: item.update(smuggled="field"),
    lambda item: item.pop("target_kind"),
], ids=["claim-text", "claim-start", "claim-source", "claim-dropped", "stance", "status", "source-text",
        "uncertainty", "content-types", "inflammatory", "inflammatory-type", "span-audit", "extra-key",
        "missing-key"])
def test_replay_rejects_any_result_field_that_differs_from_recorded_choices(replay, edit):
    d, result = deepcopy(replay)
    edit(result["items"][1])
    with pytest.raises(ValueError, match="differs from recorded choice compilation"):
        validate_output(d, result)


def test_replay_rejects_results_for_a_different_discussion(replay):
    d, result = replay
    d["comments"][0]["text"] = "Jobs rose, and prices dropped."
    with pytest.raises(ValueError, match="differs from recorded choice compilation"):
        validate_output(d, result)


def test_replay_revalidates_the_discussion_itself(replay):
    d, result = replay
    d["time_zone"] = "Nowhere/Land"
    with pytest.raises(ValueError, match="Unknown IANA time zone"):
        validate_output(d, result)


# --------------------------------------------------------------------------- _exact


@pytest.mark.parametrize("left,right,expected", [
    (1, 1, True),
    (1, True, False),
    (0, False, False),
    (1, 1.0, False),
    ("a", "a", True),
    (None, None, True),
    ({"a": 1}, {"a": 1}, True),
    ({"a": 1}, {"a": True}, False),
    ({"a": 1}, {"b": 1}, False),
    ({"a": 1}, {"a": 1, "b": 2}, False),
    ([1, 2], [1, 2], True),
    ([1, 2], [1], False),
    ([1], (1,), False),
    ([{"a": [1.0]}], [{"a": [1]}], False),
    ({"a": [{"b": None}]}, {"a": [{"b": None}]}, True),
])
def test_exact_is_type_and_shape_strict(left, right, expected):
    assert _exact(left, right) is expected
