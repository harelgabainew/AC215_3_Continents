"""Resolve inherited source context with source offsets and model choices."""

import json
import re

from antagonist_ml.catalog import ROOT

from . import argument_prompts as prompts
from .argument_extraction import TRIM
from .confidence import minimum_probability
from .literal_dates import candidates as literal_dates


def reviewed_mentions(text):
    rules = json.loads((ROOT / "configs/metric_phrases.json").read_bytes())
    hits = []
    for rule in rules:
        for m in re.finditer(r"(?<!\w)(?:" + rule["pattern"] + r")(?!\w)", text, re.I):
            hits.append((m.start(), m.end(), rule))
    accepted = []
    for a, b, rule in sorted(hits, key=lambda h: (-(h[1] - h[0]), h[0])):
        if not any(a < y and b > x for x, y, _ in accepted):
            accepted.append((a, b, rule))
    return [
        {"text": text[a:b], "start": a, "end": b, "reading": rule}
        for a, b, rule in sorted(accepted)
    ]


def resolve_context(argument, node, call):
    by = {s["id"]: s for s in argument["statements"]}
    references = {}
    for kind in ("date", "subject"):
        ref = node[kind + "_context"]
        if ref in ("self", "none"):
            continue
        if ref == "unresolved":
            return {"status": "unresolved", "reason": kind + " reference ambiguous"}
        source = (
            by[ref] if ref in by else {"text": argument["submitted_text"], "start": 0}
        )
        if kind == "date":
            hits = list(literal_dates(source["text"]).values())
            phrases = {}
            for i, a in enumerate(hits):
                for b in hits[i:]:
                    begin = a["start"]
                    prefix = re.search(
                        r"(?i)\b(?:from|between|in|during)\s+$", source["text"][:begin]
                    )
                    if prefix:
                        begin = prefix.start()
                    phrases[f"phrase{len(phrases)}"] = {
                        "text": source["text"][begin : b["end"]],
                        "start": begin,
                        "end": b["end"],
                    }
            if phrases and len(phrases) < 255:
                options = {
                    **phrases,
                    "none": "No explicit unambiguous inherited date/range in source",
                }
                request = {
                    "state": {
                        "target": node["text"],
                        "source": source["text"],
                        "argument": argument["submitted_text"],
                    },
                    "questions": {
                        "dates": prompts.choice(
                            "Which complete verbatim date phrase supplies the date context explicitly referenced by the target? For same period/interval inherit the FULL range (both endpoints) from its named antecedent, not just one endpoint. Shared leading dates govern their clauses. Never choose dates from an unrelated clause.",
                            options,
                        )
                    },
                }
                d = prompts.picked(call(request, "context_complete_dates"), request)[
                    "dates"
                ]
                if d["choice"] == "none" or d["probability"] < minimum_probability():
                    return {
                        "status": "unresolved",
                        "reason": "Complete inherited date phrase unresolved",
                    }
                phrase = phrases[d["choice"]]
                references[kind] = {
                    "text": phrase["text"],
                    "start": source["start"] + phrase["start"],
                    "end": source["start"] + phrase["end"],
                    "reference": ref,
                }
                continue
        ts = prompts.tokens(source["text"])
        options = {
            t["id"]: {"text": t["text"], "start": t["start"], "end": t["end"]}
            for t in ts
        }
        options["none"] = "Cannot resolve this reference from explicit source evidence"
        question = f"For the target {node['text']!r}, locate the exact inherited {kind} phrase in the supplied source. For dates copy only the date/range phrase, including both endpoints if present; exclude the source subject/predicate. For subject copy only the economic metric name or explicit series ID, not dates or verbs. Do not infer context merely because information is nearby. "
        request = {
            "state": {
                "target": node,
                "source_reference": source["text"],
                "argument": argument["submitted_text"],
            },
            "questions": {
                "start": prompts.choice(
                    question + "First token of that phrase?", options
                ),
                "end": prompts.choice(question + "Last token of that phrase?", options),
            },
        }
        d = prompts.picked(call(request, "context_" + kind), request)
        if any(v["choice"] == "none" for v in d.values()):
            return {"status": "unresolved", "reason": kind + " span unresolved"}
        lookup = {t["id"]: t for t in ts}
        a = lookup[d["start"]["choice"]]["start"]
        b = lookup[d["end"]["choice"]]["end"]
        if a >= b:
            return {"status": "unresolved", "reason": "Invalid inherited span"}
        quote = source["text"][a:b]
        trimmed = quote.strip(TRIM)
        a += len(quote) - len(quote.lstrip(TRIM))
        b = a + len(trimmed)
        references[kind] = {
            "text": trimmed,
            "start": source["start"] + a,
            "end": source["start"] + b,
            "reference": ref,
        }
        assert (
            argument["submitted_text"][
                references[kind]["start"] : references[kind]["end"]
            ]
            == trimmed
        )
        if any(v["probability"] < minimum_probability() for v in d.values()):
            check = {
                "state": {
                    "target": node["text"],
                    "source": source["text"],
                    "proposed_inherited_phrase": trimmed,
                },
                "questions": {
                    "faithful": prompts.choice(
                        "Does the proposed phrase faithfully supply the explicitly referenced "
                        + kind
                        + " for this target? It must include every needed date endpoint or the complete subject, with no invented information. Optional boundary words such as from/between do not change the dates. If the reference itself is ambiguous or the phrase omits needed data, choose no.",
                        {
                            "yes": "Explicit reference and complete faithful phrase.",
                            "no": "Missing/ambiguous reference or incomplete/incorrect phrase.",
                        },
                    )
                },
            }
            answer = prompts.picked(call(check, "confirm_context_" + kind), check)[
                "faithful"
            ]
            if answer["choice"] != "yes" or answer["probability"] < minimum_probability():
                return {"status": "unresolved", "reason": "Context confirmation failed"}
    query = node["text"]
    rewrites = []
    if "subject" in references:
        subject = references["subject"]["text"]
        pronoun = re.match(r"(?i)^(?:it|they|this series|that series)\b", query)
        query = subject + query[pronoun.end() :] if pronoun else subject + " " + query
        rewrites.append(
            "Replace explicit anaphoric/missing subject with model-selected source subject"
        )
    if "date" in references:
        phrase = references["date"]["text"]
        match = re.search(
            r"(?i)\b(?:(?:during|over|in|for)\s+)?(?:the\s+)?same\s+(?:period|interval|time frame)\b",
            query,
        )
        query = (
            query[: match.start()] + phrase + query[match.end() :]
            if match
            else query + " " + phrase
        )
        rewrites.append(
            "Replace explicit date anaphor or append shared date phrase selected from source"
        )
    for evidence in references.values():
        assert (
            argument["submitted_text"][evidence["start"] : evidence["end"]]
            == evidence["text"]
        )
    return {
        "status": "resolved",
        "query": query,
        "source_context": references,
        "rendering_steps": rewrites,
        "original_text": node["text"],
    }
