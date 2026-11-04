"""Closed-choice Jev experiment; no production imports, credentials or network.

The model chooses meanings and source spans. Code validates and assembles the
six-slot result. Candidate discovery is intentionally narrower than general NLP.
Protocol and thresholds must be frozen before evaluating the recorded datasets.
"""

from datetime import date
from decimal import Decimal, InvalidOperation
import math
import re


ADAPTER_VERSION = "jev-six-slot-candidates-v1"
THRESHOLD = 0.80
SERIES_IDS = ("UNRATE", "PAYEMS", "CPIAUCSL")
METADATA_FIELDS = ("title", "units", "frequency", "seasonal_adjustment", "provider")
SERIES_UNITS = {
    "UNRATE": {"percentage point", "percentage points", "percent"},
    "PAYEMS": {"jobs", "persons", "thousand jobs", "thousand persons", "percent"},
    "CPIAUCSL": {"index point", "index points", "percent"},
}
MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)
MONTHS = {key.lower(): number for number, name in enumerate(MONTH_NAMES, 1)
          for key in (name, name[:3])}
MONTHS["sept"] = 9
MONTH_PATTERN = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?"
DATE_PATTERNS = (
    ("day", re.compile(r"(?<!\w)(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})(?!\w)")),
    ("day", re.compile(rf"\b(?P<month>{MONTH_PATTERN})\s+(?P<day>\d{{1,2}})(?:st|nd|rd|th)?[,]?\s+(?P<year>\d{{4}})\b", re.I)),
    ("day", re.compile(rf"\b(?P<day>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<month>{MONTH_PATTERN})[,]?\s+(?P<year>\d{{4}})\b", re.I)),
    ("month", re.compile(rf"\b(?P<month>{MONTH_PATTERN})\s+(?P<year>\d{{4}})\b", re.I)),
)
UNIT_RE = re.compile(
    r"(?<!\w)(?:percentage\s+points?|index\s+points?|thousand\s+(?:jobs|persons)|jobs|persons|percent)(?!\w)|%",
    re.I,
)
NUMBER_RE = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?(?![\w.])")
YEAR_RE = re.compile(r"(?<![\w.])(?:1[6-9]|20|21)\d{2}(?![\w.])")
MISSING = "no_candidate"


def _overlaps(start, end, spans):
    return any(start < span[1] and end > span[0] for span in spans)


def _date_candidates(text):
    rows, excluded = [], []
    for granularity, pattern in DATE_PATTERNS:
        for match in pattern.finditer(text):
            if _overlaps(match.start(), match.end(), excluded):
                continue
            month_text = match["month"].rstrip(".").lower()
            month = int(month_text) if month_text.isdigit() else MONTHS[month_text]
            day = int(match["day"]) if granularity == "day" else 1
            iso = f"{int(match['year']):04d}-{month:02d}-{day:02d}"
            rows.append({"span": match[0], "start": match.start(), "end": match.end(),
                         "date": iso, "granularity": granularity})
            excluded.append((match.start(), match.end()))
    # A year alone is not a monthly observation. Do not mistake it for a change
    # amount; a following explicit amount unit distinguishes '2024 jobs'.
    for match in YEAR_RE.finditer(text):
        suffix = text[match.end():].lstrip()
        if not _overlaps(match.start(), match.end(), excluded) and not UNIT_RE.match(suffix):
            excluded.append((match.start(), match.end()))
    rows.sort(key=lambda row: row["start"])
    return {f"date_{i}": row for i, row in enumerate(rows)}, excluded


def _literal_candidates(text):
    dates, excluded = _date_candidates(text)
    quantities = {}
    for match in NUMBER_RE.finditer(text):
        if _overlaps(match.start(), match.end(), excluded):
            continue
        raw = match[0]
        grouping_valid = "," not in raw or re.fullmatch(r"[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", raw)
        quantities[f"amount_{len(quantities)}"] = {
            "span": raw, "start": match.start(), "end": match.end(),
            "decimal": raw.replace(",", "") if grouping_valid else None,
        }
    units = {}
    for match in UNIT_RE.finditer(text):
        unit = " ".join(match[0].lower().split())
        units[f"unit_{len(units)}"] = {
            "span": match[0], "start": match.start(), "end": match.end(),
            "unit": "percent" if unit == "%" else unit,
        }
    return dates, quantities, units


def _choice(instructions, candidates):
    if len(candidates) > 255:
        raise ValueError("Candidate discovery exceeds Jev's 255-option Choice limit")
    return {"type": "choice", "instructions": instructions,
            "criteria": candidates or {MISSING: "No source candidate was found; do not invent a value."}}


def build_request(text: str, candidate_context: list[dict]) -> dict:
    """Return only API state/questions; never accepts a case or scoring reference.

    Unknown metadata fields (including IDs, expected labels and scores) are
    discarded. The literal candidate inventory records its own coverage limits.
    """
    if not isinstance(text, str) or not text.strip() or len(text) > 8000:
        raise ValueError("A nonempty claim of at most 8000 characters is required")
    if not isinstance(candidate_context, list):
        raise ValueError("Candidate metadata must be a list")
    metadata = {}
    for record in candidate_context:
        if not isinstance(record, dict):
            raise ValueError("Candidate metadata entries must be objects")
        sid = record.get("series_id")
        if sid not in SERIES_IDS or sid in metadata:
            raise ValueError("Exactly the fixed three distinct series are required")
        if any(not isinstance(record.get(field), str) or not record[field].strip()
               for field in METADATA_FIELDS):
            raise ValueError("Required metadata fields must be nonempty strings")
        if record["frequency"].lower() != "monthly":
            raise ValueError("The fixed experiment accepts monthly series only")
        metadata[sid] = {field: record[field] for field in METADATA_FIELDS}
    if set(metadata) != set(SERIES_IDS):
        raise ValueError("Exactly UNRATE, PAYEMS and CPIAUCSL are required")
    metadata = {sid: metadata[sid] for sid in SERIES_IDS}
    dates, quantities, units = _literal_candidates(text)
    valid_dates = set()
    for candidate in dates.values():
        try:
            parsed = date.fromisoformat(candidate["date"])
            if parsed.day == 1:
                valid_dates.add(candidate["date"])
        except ValueError:
            pass
    state = {
        "claim": text,
        "series_candidates": metadata,
        "date_candidates": dates,
        "quantity_candidates": quantities,
        "unit_candidates": units,
        "candidate_coverage": {
            "date_spans": len(dates), "distinct_valid_monthly_dates": len(valid_dates),
            "quantity_spans": len(quantities), "unit_spans": len(units),
            "two_explicit_monthly_candidates": len(valid_dates) >= 2,
        },
    }
    prefix = "Interpret only what `claim` asserts, not whether it is factually true. "
    policy = (
        "The target is one U.S. seasonally adjusted series at two explicit monthly observations. "
        "Bare unemployment or unemployment rate means the U.S. general unemployment rate; "
        "bare employment is ambiguous, not automatically total nonfarm payroll employment. "
        "CPIAUCSL is the consumer price INDEX LEVEL, not an inflation RATE. "
        "A different country/state, subgroup, or seasonal adjustment cannot be discarded. "
    )
    questions = {
        "series_fit": {"type": "noul", "instructions": prefix + policy +
                       "Does the complete subject unambiguously match one of `series_candidates`?"},
        "dated_period_scope": {"type": "noul", "instructions": prefix +
            "Does the assertion compare exactly two different explicit monthly observations in `date_candidates`, "
            "without requiring a year-only period, annual average, relative/unstated date, or other temporal aggregation? "
            "A named month maps to its first-day monthly observation; a literal date must itself be the first day."},
        "direction_scope": {"type": "noul", "instructions": prefix +
            "Does the statement determine whether the later observation is higher, lower, or unchanged from the earlier one? "
            "Equal values and 'did not change' express unchanged. Negating a rise does not distinguish lower from unchanged. "
            "It must be a comparison/change, not a one-time threshold or a forecast."},
        "unsupported_qualifiers": {"type": "noul", "instructions": prefix +
            "Does faithfully representing the entire assertion require anything beyond a single endpoint level comparison "
            "and an optional positive change amount? Answer yes for causality, multiple claims/metrics, every-month or "
            "continuous/monotonic assertions, first-release/vintage claims, year-over-year transforms, forecasts, "
            "ambiguous negation (such as 'did not rise'), amount inequality bounds, or a relative-percent change "
            "whose stated baseline is later than its target. Reversing a percent baseline changes the magnitude, "
            "so do not reorder that claim into the chronological slots. "
            "Explicit equality/no change is supported. An approximate relative-percent change uses rounded-percent "
            "semantics; approximate absolute or percentage-point amounts are not supported."},
        "amount_present": {"type": "noul", "instructions": prefix +
            "Does the claim explicitly give a numerical MAGNITUDE OF CHANGE? Date numbers and index-base years are not "
            "change magnitudes. Do not infer an amount from the comparison direction or metadata."},
        "unit_compatible": {"type": "noul", "instructions": prefix + policy +
            "If a change amount is explicitly asserted, is its stated unit compatible with the named series? "
            "Relative percent/% works for all three. Absolute UNRATE changes use percentage points; PAYEMS changes use "
            "jobs/persons or thousand jobs/persons; CPIAUCSL changes use index points. Percent and percentage points differ. "
            "An unstated or unrecognized amount unit is not compatible. This answer is ignored if there is no amount."},
        "series": _choice(prefix + policy + "Which candidate matches the full subject?", metadata),
        "operator": _choice(prefix +
            "What is the LATER monthly value relative to the EARLIER monthly value? Account for reversed sentence order.",
            {"higher": "Later value exceeds earlier value.", "lower": "Later value is below earlier value.",
             "unchanged": "The two values are equal."}),
        "period_a": _choice(prefix + "Choose the EARLIER baseline observation explicitly compared in the claim.", dates),
        "period_b": _choice(prefix + "Choose the LATER target observation explicitly compared in the claim.", dates),
        "quantity": _choice(prefix +
            "Which literal is the explicitly asserted change magnitude? Do not select a date or a level threshold. "
            "Ignored when no magnitude is asserted.", quantities),
        "quantity_unit": _choice(prefix +
            "Which literal unit belongs to the explicitly asserted change magnitude? Ignored when no magnitude is asserted.", units),
    }
    return {"state": state, "questions": questions}


def _probability(value):
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and 0 <= value <= 1)


def interpret_response(payload: dict, request: dict) -> dict:
    """Separate invalid provider responses, model abstentions and code rejection."""
    gates = {"threshold": THRESHOLD, "nouls": {}, "choices": {}}

    def finish(status, reason, prediction=None):
        return {"status": status, "prediction": prediction, "reason": reason, "model_gates": gates}

    if not isinstance(payload, dict) or not isinstance(payload.get("answers"), dict):
        return finish("invalid_response", "Missing or malformed answers object")
    if not isinstance(request, dict) or not isinstance(request.get("questions"), dict):
        return finish("code_rejected", "Malformed request context")
    answers, questions = payload["answers"], request["questions"]
    if set(answers) != set(questions):
        return finish("invalid_response", "Answer IDs do not match the requested questions")
    for name, question in questions.items():
        answer = answers[name]
        if not isinstance(answer, dict) or answer.get("type") != question.get("type"):
            return finish("invalid_response", f"Wrong answer type for {name}")
        if question["type"] == "noul":
            if not _probability(answer.get("noul")):
                return finish("invalid_response", f"Invalid Noul probability for {name}")
            gates["nouls"][name] = answer["noul"]
        elif question["type"] == "choice":
            probabilities = answer.get("probabilities")
            choice = answer.get("choice")
            if (not isinstance(choice, str) or choice not in question["criteria"]
                    or not isinstance(probabilities, dict) or set(probabilities) != set(question["criteria"])
                    or not all(_probability(p) for p in probabilities.values())
                    or abs(sum(probabilities.values()) - 1) > 0.001
                    or not _probability(answer.get("confidence"))):
                return finish("invalid_response", f"Malformed Choice answer for {name}")
            if probabilities[choice] < max(probabilities.values()) - 1e-9:
                return finish("invalid_response", f"Selected option is not maximal for {name}")
            gates["choices"][name] = {"choice": choice, "probabilities": probabilities,
                                      "confidence": answer["confidence"], "selected_probability": probabilities[choice]}
        else:
            return finish("code_rejected", f"Unsupported experiment question type for {name}")
    required = ("series_fit", "dated_period_scope", "direction_scope", "unsupported_qualifiers", "amount_present", "unit_compatible")
    if any(name not in gates["nouls"] for name in required):
        return finish("code_rejected", "Request is missing protocol gates")
    n = gates["nouls"]
    failures = [name for name in required[:3] if n[name] < THRESHOLD]
    if n["unsupported_qualifiers"] > 1 - THRESHOLD + 1e-12:
        failures.append("unsupported_qualifiers")
    amount = n["amount_present"] >= THRESHOLD
    if not amount and n["amount_present"] > 1 - THRESHOLD + 1e-12:
        failures.append("amount_presence_uncertain")
    selected_questions = ["series", "operator", "period_a", "period_b"]
    if amount:
        selected_questions += ["quantity", "quantity_unit"]
        if n["unit_compatible"] < THRESHOLD:
            failures.append("unit_compatible")
    gates["amount_used"] = amount
    gates["required_choices"] = selected_questions
    for name in selected_questions:
        if name not in gates["choices"]:
            return finish("code_rejected", f"Request is missing {name}")
        if gates["choices"][name]["selected_probability"] < THRESHOLD:
            failures.append(f"{name}_probability")
    gates["failed_model_gates"] = failures
    if failures:
        return finish("abstained", "Model gate(s): " + ", ".join(failures))
    choose = lambda name: gates["choices"][name]["choice"]
    try:
        state = request["state"]
        original_dates, original_quantities, original_units = _literal_candidates(state["claim"])
        if (state["date_candidates"] != original_dates or state["quantity_candidates"] != original_quantities
                or state["unit_candidates"] != original_units):
            return finish("code_rejected", "Candidate inventory no longer matches literal source spans")
        sid, operator = choose("series"), choose("operator")
        if sid not in SERIES_IDS or sid not in state["series_candidates"] or operator not in {"higher", "lower", "unchanged"}:
            return finish("code_rejected", "Selected series or operator is outside the protocol")
        a = original_dates[choose("period_a")]["date"]
        b = original_dates[choose("period_b")]["date"]
        day_a, day_b = date.fromisoformat(a), date.fromisoformat(b)
        if day_a.day != 1 or day_b.day != 1 or day_a >= day_b:
            return finish("code_rejected", "Dates must be distinct chronological first-day monthly observations")
        quantity, unit = None, None
        if amount:
            quantity = original_quantities[choose("quantity")]["decimal"]
            unit = original_units[choose("quantity_unit")]["unit"]
            if not isinstance(quantity, str) or not re.fullmatch(r"-?\d+(?:\.\d+)?", quantity):
                return finish("code_rejected", "Quantity is not an exact supported decimal literal")
            number = Decimal(quantity)
            if not number.is_finite() or number <= 0 or operator == "unchanged":
                return finish("code_rejected", "A positive change amount requires higher or lower")
            if unit not in SERIES_UNITS[sid]:
                return finish("code_rejected", "The selected literal unit is not reviewed for this series")
        return finish("grounded", "Model gates and local six-slot validation passed", {
            "series_id": sid, "period_a": a, "period_b": b, "operator": operator,
            "claimed_quantity": quantity, "claimed_quantity_unit": unit,
        })
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return finish("code_rejected", "Selected candidate is absent or fails date/quantity validation")
