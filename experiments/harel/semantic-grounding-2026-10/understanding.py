"""Offline C/D experiments. Nothing here is imported by the application.

C is a classical learned structured extractor, not a transformer fine-tune:
independent TF-IDF classifiers predict categorical fields and a learned token
BIO tagger selects date roles. Calendar normalization and final validity checks
remain deterministic. D learns four pre-verification eligibility classes; it
does not predict whether an economic assertion is factually true.

Run `train` before `evaluate`. Training only uses train/validation rows. The
model, selection record and hashes are saved before any test predictions.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys
import time

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "ml/src"), str(ROOT / "packages/contracts/src")]
from antagonist_contracts import SeriesCandidate  # noqa: E402
from antagonist_ml.catalog import CATALOG  # noqa: E402
from antagonist_ml.inference.grounding import ClaimGrounder  # noqa: E402
from antagonist_ml.inference.time_resolution import (  # noqa: E402
    MONTHS,
    RELATIVE,
    observation_date,
    resolve_period,
    time_context,
)
from antagonist_ml.periods import ANNUAL_MEAN  # noqa: E402

FIELDS = (
    "series_id", "operator", "transformation", "aggregation", "geography",
    "frequency", "seasonal_adjustment", "unit", "comparison_basis",
)
DATE_FIELDS = ("period_a", "period_b")
CORE_FIELDS = ("series_id", "operator", "period_a", "period_b", "transformation", "aggregation", "comparison_basis")
LABELS = ("answerable", "ambiguous", "unsupported_inference", "out_of_coverage")
SEED = 215
CS = (0.1, 1.0, 10.0)
CAUSAL = re.compile(
    r"\b(because|caused?|causing|due to|led to|leads to|responsible for|"
    r"proves?|prove that|guarantees?|will|forecast|predict|would have|"
    r"thanks to|as a result of)\b", re.I,
)
TOKEN = re.compile(r"\w+|[^\w\s]")
MONTH = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + ")"
# Unlike the full-match production grammar, span scanning cannot consume an
# arbitrary word such as 'from' as a putative month and lose the following year.
SPAN_PERIOD = rf"(?:{RELATIVE}|\d{{4}}-\d{{2}}(?:-\d{{2}})?|{MONTH}\.?\s+\d{{1,2}},?\s+\d{{4}}|\d{{1,2}}\s+{MONTH}\.?\s+\d{{4}}|{MONTH}\.?\s+\d{{4}}|\d{{4}})"
DATE = re.compile(rf"(?<!\w){SPAN_PERIOD}(?!\w)", re.I)
NOW = datetime(2026, 10, 17, 12, tzinfo=timezone.utc)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def context(row):
    return time_context(row.get("reference_date", "2026-10-17"), row.get("time_zone", "UTC"), NOW)


def date_candidates(row):
    result = []
    for match in DATE.finditer(row["text"]):
        try:
            period = resolve_period(match.group(), context(row))
        except (ValueError, KeyError, OverflowError, IndexError):
            continue
        result.append({"start": match.start(), "end": match.end(), "period": period})
    return result


def word(text):
    return re.sub(r"\d", "#", text.lower())


def token_rows(row):
    tokens = list(TOKEN.finditer(row["text"]))
    candidates = date_candidates(row)
    features, labels = [], []
    spec = row.get("spec") or {}
    for index, token in enumerate(tokens):
        feature = {"word": word(token.group()), "is_number": token.group().isdigit()}
        for offset in (-2, -1, 1, 2):
            neighbor = index + offset
            feature[f"word_{offset}"] = word(tokens[neighbor].group()) if 0 <= neighbor < len(tokens) else "BOUNDARY"
        candidate_index = next((i for i, item in enumerate(candidates) if item["start"] <= token.start() < item["end"]), None)
        label = "O"
        if candidate_index is not None:
            item = candidates[candidate_index]
            period = item["period"]
            first = not any(item["start"] <= old.start() < token.start() for old in tokens[:index])
            feature.update({
                "date": True,
                "granularity": period.granularity,
                "date_index": str(candidate_index),
                "date_count": str(len(candidates)),
                "date_first_token": first,
                "before_date": word(row["text"][:item["start"]].split()[-1]) if row["text"][:item["start"]].split() else "BOUNDARY",
                "after_date": word(row["text"][item["end"]:].split()[0]) if row["text"][item["end"]:].split() else "BOUNDARY",
            })
            for field, role in (("period_a", "A"), ("period_b", "B")):
                if period.start.isoformat() == spec.get(field):
                    label = ("B-" if first else "I-") + role
                    break
        else:
            feature["date"] = False
        # Explicit automatically derived training spans take precedence over
        # matching normalized target dates when the dataset provides them.
        if "date_spans" in row:
            label = "O"
            for span in row["date_spans"]:
                if span["start"] <= token.start() < span["end"]:
                    role = "A" if span["role"] == "period_a" else "B"
                    first = not any(span["start"] <= old.start() < token.start() for old in tokens[:index])
                    label = ("B-" if first else "I-") + role
                    break
        features.append(feature)
        labels.append(label)
    return tokens, candidates, features, labels


def classifier(c, labels):
    if len(set(labels)) == 1:
        return DummyClassifier(strategy="most_frequent")
    return LogisticRegression(C=c, max_iter=1500, class_weight="balanced", random_state=SEED)


def fit_tagger(rows, c):
    records = [token_rows(row) for row in rows]
    features = [feature for record in records for feature in record[2]]
    labels = [label for record in records for label in record[3]]
    vectorizer = DictVectorizer()
    matrix = vectorizer.fit_transform(features)
    model = classifier(c, labels).fit(matrix, labels)
    return vectorizer, model


def learned_dates(row, tagger):
    tokens, candidates, features, _ = token_rows(row)
    empty = {"period_a": None, "period_b": None}
    if not candidates:
        return empty
    vectorizer, model = tagger
    probabilities = model.predict_proba(vectorizer.transform(features))
    classes = list(model.classes_)
    scores = []
    for item in candidates:
        indices = [i for i, token in enumerate(tokens) if item["start"] <= token.start() < item["end"]]
        score = {}
        for role in ("A", "B"):
            columns = [classes.index(tag) for tag in (f"B-{role}", f"I-{role}") if tag in classes]
            score[role] = float(probabilities[np.ix_(indices, columns)].sum(axis=1).mean()) if columns else 0.0
        scores.append(score)
    if len(candidates) == 1:
        if re.search(r"year[ -]over[ -]year", row["text"], re.I):
            end = candidates[0]["period"].start
            try:
                return {"period_a": end.replace(year=end.year - 1).isoformat(), "period_b": end.isoformat()}
            except ValueError:
                return empty
        return empty
    a, b = max(itertools.permutations(range(len(candidates)), 2), key=lambda pair: scores[pair[0]]["A"] + scores[pair[1]]["B"])
    return {"period_a": candidates[a]["period"].start.isoformat(), "period_b": candidates[b]["period"].start.isoformat()}


def fit_fields(rows, validation):
    train = [row for row in rows if row.get("spec")]
    validate = [row for row in validation if row.get("spec")]
    vectorizer = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    ])
    matrix = vectorizer.fit_transform([row["text"] for row in train])
    dev = vectorizer.transform([row["text"] for row in validate])
    models, selection = {}, {}
    for field in FIELDS:
        labels = [str(row["spec"].get(field) or "UNKNOWN") for row in train]
        truth = [str(row["spec"].get(field) or "UNKNOWN") for row in validate]
        trials = []
        for c in CS:
            model = classifier(c, labels).fit(matrix, labels)
            score = f1_score(truth, model.predict(dev), average="macro", zero_division=0)
            trials.append((score, c, model))
        score, selected_c, model = max(trials, key=lambda trial: (trial[0], -trial[1]))
        models[field] = model
        selection[field] = {"C": selected_c, "validation_macro_f1": score, "trials": [{"C": c, "macro_f1": s} for s, c, _ in trials]}
    tagger_trials = []
    for c in CS:
        tagger = fit_tagger(rows, c)
        predictions = [learned_dates(row, tagger) for row in validate]
        score = np.mean([all(pred[field] == row["spec"].get(field) for field in DATE_FIELDS) for pred, row in zip(predictions, validate)])
        tagger_trials.append((float(score), c, tagger))
    score, selected_c, tagger = max(tagger_trials, key=lambda trial: (trial[0], -trial[1]))
    selection["date_tagger"] = {"C": selected_c, "validation_pair_accuracy": score, "trials": [{"C": c, "pair_accuracy": s} for s, c, _ in tagger_trials]}
    majority = {field: Counter(str(row["spec"].get(field) or "UNKNOWN") for row in train).most_common(1)[0][0] for field in FIELDS}
    return {"vectorizer": vectorizer, "models": models, "tagger": tagger, "majority": majority}, selection


def fit_status(rows, validation):
    vectorizer = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    ])
    labels = [row["status"] for row in rows]
    matrix = vectorizer.fit_transform([row["text"] for row in rows])
    dev = vectorizer.transform([row["text"] for row in validation])
    truth = [row["status"] for row in validation]
    trials = []
    for c in CS:
        model = classifier(c, labels).fit(matrix, labels)
        score = f1_score(truth, model.predict(dev), labels=list(LABELS), average="macro", zero_division=0)
        trials.append((score, c, model))
    score, selected_c, model = max(trials, key=lambda trial: (trial[0], -trial[1]))
    # Select the answerable threshold on validation only. At most 5% of
    # nonanswerable validation rows may be accepted before deterministic guards.
    proba = model.predict_proba(dev)
    answer_column = list(model.classes_).index("answerable")
    raw = model.predict(dev)
    unsafe = np.array([label != "answerable" for label in truth])
    thresholds = []
    for threshold in (0.25, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.01):
        accepted = (raw == "answerable") & (proba[:, answer_column] >= threshold)
        rate = float(accepted[unsafe].mean()) if unsafe.any() else 0.0
        recall = float(accepted[~unsafe].mean()) if (~unsafe).any() else 0.0
        thresholds.append({"threshold": threshold, "unsupported_accept_rate": rate, "answerable_recall": recall})
    eligible = [trial for trial in thresholds if trial["unsupported_accept_rate"] <= 0.05]
    chosen = max(eligible, key=lambda trial: (trial["answerable_recall"], -trial["threshold"]))
    return {"vectorizer": vectorizer, "model": model, "threshold": chosen["threshold"], "majority": Counter(labels).most_common(1)[0][0]}, {
        "C": selected_c, "validation_macro_f1": score,
        "trials": [{"C": c, "macro_f1": s} for s, c, _ in trials],
        "threshold_selection": thresholds, "selected_threshold": chosen,
    }


def learned_spec(row, bundle):
    matrix = bundle["vectorizer"].transform([row["text"]])
    result = {field: str(model.predict(matrix)[0]) for field, model in bundle["models"].items()}
    result.update(learned_dates(row, bundle["tagger"]))
    return result


def simple_spec(row, bundle):
    result = dict(bundle["majority"])
    candidates = date_candidates(row)
    result.update({field: candidates[index]["period"].start.isoformat() if len(candidates) > index else None for index, field in enumerate(DATE_FIELDS)})
    return result


def candidates_for_rules():
    return [SeriesCandidate(
        series_id=series_id, title=meta["title"], units=meta["units"],
        frequency=meta["frequency"], seasonal_adjustment=meta["seasonal_adjustment"],
        provider="FRED", chunk_id="experiment-oracle-presence", score=1.0,
        score_type="oracle_candidate_presence", embedding_revision=CATALOG["embedding_revision"],
    ) for series_id, meta in CATALOG["series"].items()]


def rule_prediction(row, grounder, candidates):
    claim = grounder.ground(row["text"], candidates, context=context(row))
    meta = CATALOG["series"].get(claim.series_id, {})
    spec = {
        "series_id": claim.series_id, "operator": claim.operator,
        "transformation": claim.transformation,
        "aggregation": "annual_mean" if claim.aggregation == ANNUAL_MEAN else "point" if claim.aggregation else None,
        "geography": claim.geography, "frequency": meta.get("frequency"),
        "seasonal_adjustment": meta.get("seasonal_adjustment"), "unit": claim.unit,
        "period_a": claim.period_a, "period_b": claim.period_b,
        "comparison_basis": claim.comparison_basis,
    }
    if CAUSAL.search(row["text"]):
        status = "unsupported_inference"
    elif not claim.unresolved_fields and claim.series_id:
        status = "answerable"
    elif re.search(r"\b(?:mars|martian|happiness|crime|cancer|bitcoin sentiment)\b", row["text"], re.I):
        status = "out_of_coverage"
    else:
        status = "ambiguous"
    return spec, status, list(claim.unresolved_fields)


def guard(row, spec):
    """Calendar and metadata checks only; no access to expected labels."""
    if CAUSAL.search(row["text"]):
        return "unsupported_inference"
    meta = CATALOG["series"].get(spec["series_id"])
    if not meta:
        return "unknown_series"
    for field, source in (("frequency", "frequency"), ("unit", "units"), ("seasonal_adjustment", "seasonal_adjustment")):
        if spec[field] != meta[source]:
            return f"inconsistent_{field}"
    if meta["geography"] != "As defined by the FRED series" and spec["geography"] != meta["geography"]:
        return "inconsistent_geography"
    periods = date_candidates(row)
    if len(periods) < 2 and not re.search(r"year[ -]over[ -]year", row["text"], re.I):
        return "missing_comparison_dates"
    for field in DATE_FIELDS:
        if not spec[field]:
            return "missing_date"
        matching = [item["period"] for item in periods if item["period"].start.isoformat() == spec[field]]
        if matching:
            try:
                observation_date(matching[0], meta, annual=spec["aggregation"] == "annual_mean", context=context(row))
            except (ValueError, KeyError):
                return "unsupported_period"
        if spec[field] < meta["observation_start"] or spec[field] > meta["observation_end"]:
            return "outside_catalog_coverage"
    return None


def spec_metrics(rows, predictions):
    # The public ClaimSpec default is point; independent challenge annotations
    # written before the optional field was added omit it rather than marking
    # the comparison basis unknown.
    selected = [({"comparison_basis": "point", **row["spec"]}, prediction) for row, prediction in zip(rows, predictions) if row.get("spec")]
    result = {"n": len(selected), "fields": {}}
    if not selected:
        result.update({"exact_match": None, "core_exact_match": None})
        return result
    for field in (*FIELDS, *DATE_FIELDS):
        truth = [str(gold.get(field) or "MISSING") for gold, _ in selected]
        predicted = [str(pred.get(field) or "MISSING") for _, pred in selected]
        result["fields"][field] = {
            "accuracy": accuracy_score(truth, predicted),
            "macro_f1": f1_score(truth, predicted, average="macro", zero_division=0),
        }
    result["exact_match"] = float(np.mean([all((gold.get(field) or None) == (pred.get(field) or None) for field in (*FIELDS, *DATE_FIELDS)) for gold, pred in selected])) if selected else None
    result["core_exact_match"] = float(np.mean([all(gold.get(field) == pred.get(field) for field in CORE_FIELDS) for gold, pred in selected])) if selected else None
    return result


def status_metrics(rows, predictions, accepted=None):
    truth = [row["status"] for row in rows]
    accepted = np.array([prediction == "answerable" for prediction in predictions] if accepted is None else accepted, dtype=bool)
    unsafe = np.array([label != "answerable" for label in truth])
    return {
        "n": len(rows), "accuracy": accuracy_score(truth, predictions),
        "macro_f1": f1_score(truth, predictions, labels=list(LABELS), average="macro", zero_division=0),
        "labels": list(LABELS), "confusion_matrix": confusion_matrix(truth, predictions, labels=list(LABELS)).tolist(),
        "accepted": int(accepted.sum()), "unsupported_answers": int((accepted & unsafe).sum()),
        "unsupported_answer_rate_among_nonanswerable": float(accepted[unsafe].mean()) if unsafe.any() else None,
        "unsupported_fraction_among_accepted": float(unsafe[accepted].mean()) if accepted.any() else None,
        "answerable_acceptance_recall": float(accepted[~unsafe].mean()) if (~unsafe).any() else None,
    }


def train(data, output):
    rows = load_rows(data)
    train_rows = [row for row in rows if row["split"] == "train"]
    validation = [row for row in rows if row["split"] in ("validation", "dev")]
    assert train_rows and validation, "Need frozen train and validation partitions"
    groups = {split: {re.sub(r"\W+", " ", row["text"].lower()).strip() for row in rows if row["split"] == split} for split in {row["split"] for row in rows}}
    overlap = {f"{a}/{b}": len(groups[a] & groups[b]) for a, b in itertools.combinations(sorted(groups), 2)}
    if any(overlap.values()):
        raise ValueError(f"Cross-split duplicate text: {overlap}")
    start = time.perf_counter()
    extractor, extraction_selection = fit_fields(train_rows, validation)
    status, status_selection = fit_status(train_rows, validation)
    output.mkdir(parents=True, exist_ok=True)
    model_path = output / "understanding.joblib"
    joblib.dump({"extractor": extractor, "status": status, "seed": SEED}, model_path, compress=3)
    write_json(output / "selection.json", {
        "frozen_at": datetime.now(timezone.utc).isoformat(), "data_sha256": sha(data),
        "code_sha256": sha(__file__), "model_sha256": sha(model_path),
        "train_rows": len(train_rows), "validation_rows": len(validation),
        "cross_split_duplicate_text": overlap, "seed": SEED, "C_grid": CS,
        "extraction": extraction_selection, "status": status_selection,
        "training_seconds": time.perf_counter() - start,
        "test_used_for_selection": False,
        "method": "C: independent TF-IDF categorical heads plus token BIO date-role logistic tagger. D: TF-IDF four-class logistic classifier. Deterministic date normalization/decoding and metadata guards.",
    })
    print(json.dumps({"trained": str(model_path), "train_rows": len(train_rows), "validation_rows": len(validation), "seconds": time.perf_counter() - start}), flush=True)


def evaluate(data, output, split="test", report_name="evaluation"):
    rows = [row for row in load_rows(data) if split == "all" or row["split"] == split]
    assert rows, "No evaluation rows"
    selection = json.loads((output / "selection.json").read_text(encoding="utf-8"))
    assert sha(output / "understanding.joblib") == selection["model_sha256"]
    bundle = joblib.load(output / "understanding.joblib")
    grounder, candidates = ClaimGrounder(), candidates_for_rules()
    predictions = []
    start = time.perf_counter()
    for row in rows:
        begin = time.perf_counter()
        predicted = learned_spec(row, bundle["extractor"])
        matrix = bundle["status"]["vectorizer"].transform([row["text"]])
        model = bundle["status"]["model"]
        status = str(model.predict(matrix)[0])
        probabilities = dict(zip(map(str, model.classes_), map(float, model.predict_proba(matrix)[0])))
        threshold_accept = status == "answerable" and probabilities["answerable"] >= bundle["status"]["threshold"]
        issue = guard(row, predicted)
        elapsed = (time.perf_counter() - begin) * 1000
        rule_spec, rule_status, unresolved = rule_prediction(row, grounder, candidates)
        predictions.append({
            "id": row["id"], "text": row["text"], "source": row.get("source"), "family": row.get("family"),
            "status_scoring_valid": not row.get("capability", {}).get("requires_source_context", False),
            "expected_status": row["status"], "expected_spec": row.get("spec"),
            "learned_spec": predicted, "learned_status": status, "status_probabilities": probabilities,
            "threshold_accept": threshold_accept, "constrained_accept": threshold_accept and issue is None,
            "guard_reason": issue, "inference_ms": elapsed,
            "rule_spec": rule_spec, "rule_status": rule_status, "rule_unresolved": unresolved,
            "simple_spec": simple_spec(row, bundle["extractor"]),
        })
    metrics = {
        "model_sha256": selection["model_sha256"], "data_sha256": sha(data),
        "training_code_sha256": selection["code_sha256"], "evaluation_code_sha256": sha(__file__),
        "split": split, "n": len(rows), "seed": SEED, "selected_before_test": True,
        "C": {name: spec_metrics(rows, [pred[key] for pred in predictions]) for name, key in (
            ("majority_fields_first_dates", "simple_spec"), ("production_rules_oracle_candidates", "rule_spec"), ("trained_hybrid_extractor", "learned_spec"))},
        "D": {
            "majority": status_metrics(rows, [bundle["status"]["majority"]] * len(rows)),
            "production_grammar_plus_basic_scope_keywords": status_metrics(rows, [pred["rule_status"] for pred in predictions]),
            "trained_raw": status_metrics(rows, [pred["learned_status"] for pred in predictions]),
            "trained_threshold": status_metrics(rows, [pred["learned_status"] for pred in predictions], [pred["threshold_accept"] for pred in predictions]),
            "trained_threshold_and_guards": status_metrics(rows, [pred["learned_status"] for pred in predictions], [pred["constrained_accept"] for pred in predictions]),
        },
        "slices": {}, "guard_reasons": dict(Counter(pred["guard_reason"] for pred in predictions if pred["guard_reason"])),
        "latency_ms": {"median": float(np.median([pred["inference_ms"] for pred in predictions])), "p95": float(np.percentile([pred["inference_ms"] for pred in predictions], 95))},
        "evaluation_seconds": time.perf_counter() - start,
        "limitations": [
            "Agent-authored or templated labels are not an independently human-annotated natural-claim benchmark.",
            "C is a classical hybrid trained extractor, not a fine-tuned generative transformer.",
            "Structured exact match covers the eleven declared fields, not claimed quantities or all fields of production ClaimSpec.",
            "BIO labels are derived from training date annotations. Calendar normalization and constrained date-span decoding are deterministic.",
            "The production rule baseline receives all catalog candidates, isolating grammar from retrieval errors.",
            "D scope judgments are made before fetching observations; answerable does not guarantee data availability or factual truth.",
            "Thresholds and hyperparameters are chosen only on validation. Guard improvements are deterministic, not learned gains.",
        ],
    }
    token_truth, token_predictions = [], []
    tag_vectorizer, tag_model = bundle["extractor"]["tagger"]
    for row in rows:
        if row.get("spec"):
            _, _, features, labels = token_rows(row)
            token_truth.extend(labels)
            token_predictions.extend(tag_model.predict(tag_vectorizer.transform(features)))
    metrics["C_date_tagger"] = {
        "tokens": len(token_truth),
        "macro_f1_excluding_O": f1_score(token_truth, token_predictions, labels=["B-A", "I-A", "B-B", "I-B"], average="macro", zero_division=0) if token_truth else None,
        "micro_f1_excluding_O": f1_score(token_truth, token_predictions, labels=["B-A", "I-A", "B-B", "I-B"], average="micro", zero_division=0) if token_truth else None,
        "note": "Token scores and calendar-normalized field accuracy are reported separately; constrained decoding can recover a date even when BIO tags are imperfect.",
    }
    metrics["C_unseen_test_labels"] = {
        field: sorted({str(({"comparison_basis": "point", **row["spec"]}).get(field) or "UNKNOWN") for row in rows if row.get("spec")} - set(map(str, model.classes_)))
        for field, model in bundle["extractor"]["models"].items()
    }
    accepted_answerable = [pred for pred in predictions if pred["constrained_accept"] and pred["expected_status"] == "answerable" and pred["expected_spec"]]
    wrong = sum(any(({"comparison_basis": "point", **pred["expected_spec"]}).get(field) != pred["learned_spec"].get(field) for field in CORE_FIELDS) for pred in accepted_answerable)
    accepted_count = sum(pred["constrained_accept"] for pred in predictions)
    unsafe_count = sum(pred["constrained_accept"] and pred["expected_status"] != "answerable" for pred in predictions)
    unscored_count = accepted_count - unsafe_count - len(accepted_answerable)
    metrics["C_D_joint"] = {
        "accepted_answerable_with_spec": len(accepted_answerable),
        "wrong_core_spec_among_accepted_answerable": wrong,
        "wrong_core_spec_fraction_among_accepted_answerable": wrong / len(accepted_answerable) if accepted_answerable else None,
        "unsupported_or_wrong_spec_among_accepted": unsafe_count + wrong,
        "unsupported_or_wrong_spec_fraction_among_accepted": (unsafe_count + wrong) / accepted_count if accepted_count else None,
        "accepted_answerable_without_comparable_spec": unscored_count,
        "reported_error_fraction_is_lower_bound": unscored_count > 0,
        "note": "An answerability classifier cannot protect against a wrong operator, series or date extracted from an otherwise answerable claim. These are interpretation errors, not FRED verdict accuracy. Accepted answerables without comparable annotations remain unscored; the fraction is then a lower bound.",
    }
    for family in sorted({row.get("family", "unspecified") for row in rows}):
        indices = [index for index, row in enumerate(rows) if row.get("family", "unspecified") == family]
        subset = [rows[index] for index in indices]
        selected = [predictions[index] for index in indices]
        metrics["slices"][family] = {
            "C": spec_metrics(subset, [pred["learned_spec"] for pred in selected]) if any(row.get("spec") for row in subset) else None,
            "D": status_metrics(subset, [pred["learned_status"] for pred in selected], [pred["constrained_accept"] for pred in selected]),
        }
    # A release-excerpt label can depend on context that was deliberately not
    # supplied to this text-only model. Do not publish an accuracy against that
    # different input task. Preserve predictions and observed gate behavior.
    missing_context = [pred for pred in predictions if not pred["status_scoring_valid"]]
    if missing_context:
        metrics["D"] = None
        for entry in metrics["slices"].values():
            entry["D"] = None
        metrics["C_D_joint"] = None
        metrics["unscored_context_diagnostics"] = {
            "rows_requiring_omitted_source_context": len(missing_context),
            "raw_status_prediction_counts": dict(Counter(pred["learned_status"] for pred in predictions)),
            "raw_answerable_predictions": sum(pred["learned_status"] == "answerable" for pred in predictions),
            "guarded_acceptances": sum(pred["constrained_accept"] for pred in predictions),
            "reason": "Annotation statuses require source context and release vintage; the model received only the isolated excerpt. No status accuracy or unsafe-answer rate is valid for this mismatched input task.",
        }
    write_json(output / f"{report_name}.json", metrics)
    (output / f"{report_name}-predictions.jsonl").write_text("".join(json.dumps(pred, ensure_ascii=False) + "\n" for pred in predictions), encoding="utf-8")
    print(json.dumps({"report": str(output / f"{report_name}.json"), "n": len(rows), "C_exact_match": metrics["C"]["trained_hybrid_extractor"]["exact_match"], "D_macro_f1": metrics["D"]["trained_raw"]["macro_f1"] if metrics["D"] else None, "guarded_unsafe_rate": metrics["D"]["trained_threshold_and_guards"]["unsupported_answer_rate_among_nonanswerable"] if metrics["D"] else None}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("train", "evaluate"))
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--split", default="test")
    parser.add_argument("--report-name", default="evaluation")
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        if args.stage == "train":
            train(args.data, args.output)
        else:
            evaluate(args.data, args.output, args.split, args.report_name)


if __name__ == "__main__":
    main()
