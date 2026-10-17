"""Exploratory, genuinely fine-tuned MiniLM comparison for tasks C and D.

The external test sets were already examined in the classical experiment. They
are reused without phrase additions or test-driven tuning, but cannot be called
new untouched confirmation. Only train/validation data select this checkpoint.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import itertools
import json
from pathlib import Path
import random
import re
import time

import numpy as np
from sklearn.metrics import f1_score
import torch
from torch import nn
from transformers import AutoConfig, AutoModel, AutoTokenizer

import understanding as base

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
SEED = 42
EPOCHS = 3
BATCH = 16
MAX_LENGTH = 192
TAGS = ["O", "B-A", "I-A", "B-B", "I-B"]


def seed():
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    torch.set_num_threads(2)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True


class Extractor(nn.Module):
    def __init__(self, encoder, labels):
        super().__init__()
        self.encoder = encoder
        self.dropout = nn.Dropout(0.1)
        size = encoder.config.hidden_size
        self.fields = nn.ModuleDict({field: nn.Linear(size, len(values)) for field, values in labels.items()})
        self.status = nn.Linear(size, len(base.LABELS))
        self.dates = nn.Linear(size, len(TAGS))

    def forward(self, inputs):
        hidden = self.encoder(**inputs).last_hidden_state
        mask = inputs["attention_mask"].unsqueeze(-1)
        pooled = self.dropout((hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1))
        return {field: head(pooled) for field, head in self.fields.items()}, self.status(pooled), self.dates(self.dropout(hidden))


def encode(rows, tokenizer):
    encoded = tokenizer([row["text"] for row in rows], padding=True, truncation=True, max_length=MAX_LENGTH, return_offsets_mapping=True, return_tensors="pt")
    offsets = encoded.pop("offset_mapping").tolist()
    return dict(encoded), offsets


def gold_tags(row, offsets):
    spans = row.get("date_spans")
    if spans is None:
        spec = row.get("spec") or {}
        spans = []
        for item in base.date_candidates(row):
            for field in base.DATE_FIELDS:
                if item["period"].start.isoformat() == spec.get(field):
                    spans.append({"start": item["start"], "end": item["end"], "role": field})
                    break
    labels, seen = [], set()
    for start, end in offsets:
        if start == end:
            labels.append(-100)
            continue
        label = "O"
        for index, span in enumerate(spans):
            if start < span["end"] and end > span["start"]:
                role = "A" if span["role"] == "period_a" else "B"
                label = ("I-" if index in seen else "B-") + role
                seen.add(index)
                break
        labels.append(TAGS.index(label))
    return labels


def decode_dates(row, offsets, probabilities):
    empty = {"period_a": None, "period_b": None}
    candidates = base.date_candidates(row)
    if not candidates:
        return empty
    scores = []
    for item in candidates:
        indices = [index for index, (start, end) in enumerate(offsets) if start != end and start < item["end"] and end > item["start"]]
        scores.append({role: float(probabilities[indices][:, [TAGS.index(f"B-{role}"), TAGS.index(f"I-{role}")]].sum(axis=1).mean()) if indices else 0.0 for role in ("A", "B")})
    if len(candidates) == 1:
        if re.search(r"year[ -]over[ -]year", row["text"], re.I):
            end = candidates[0]["period"].start
            try:
                return {"period_a": end.replace(year=end.year - 1).isoformat(), "period_b": end.isoformat()}
            except ValueError:
                pass
        return empty
    a, b = max(itertools.permutations(range(len(candidates)), 2), key=lambda pair: scores[pair[0]]["A"] + scores[pair[1]]["B"])
    return {"period_a": candidates[a]["period"].start.isoformat(), "period_b": candidates[b]["period"].start.isoformat()}


@torch.no_grad()
def predict(model, tokenizer, labels, rows, device):
    model.eval()
    result = []
    for start in range(0, len(rows), BATCH):
        batch = rows[start:start + BATCH]
        if device == "cuda":
            torch.cuda.synchronize()
        begin = time.perf_counter()
        inputs, offsets = encode(batch, tokenizer)
        field_logits, status_logits, date_logits = model({key: value.to(device) for key, value in inputs.items()})
        field_indices = {field: logits.argmax(-1).cpu().tolist() for field, logits in field_logits.items()}
        status_probs = status_logits.softmax(-1).cpu().numpy()
        date_probs = date_logits.softmax(-1).cpu().numpy()
        if device == "cuda":
            torch.cuda.synchronize()
        elapsed = (time.perf_counter() - begin) * 1000 / len(batch)
        for index, row in enumerate(batch):
            spec = {field: values[field_indices[field][index]] for field, values in labels.items()}
            spec.update(decode_dates(row, offsets[index], date_probs[index]))
            result.append({
                "learned_spec": spec,
                "learned_status": base.LABELS[int(status_probs[index].argmax())],
                "status_probabilities": dict(zip(base.LABELS, map(float, status_probs[index]))),
                "token_gold": gold_tags(row, offsets[index]),
                "token_predicted": date_probs[index].argmax(-1).tolist(),
                "inference_ms": elapsed,
            })
    return result


def encoder_hash(model):
    digest = hashlib.sha256()
    for name, tensor in model.encoder.state_dict().items():
        digest.update(name.encode())
        digest.update(tensor.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def train(data, output, device):
    seed()
    rows = base.load_rows(data)
    training = [row for row in rows if row["split"] == "train"]
    validation = [row for row in rows if row["split"] == "validation"]
    assert training and validation
    output.mkdir(parents=True, exist_ok=True)
    labels = {field: sorted({str(row["spec"].get(field) or "UNKNOWN") for row in training if row.get("spec")}) for field in base.FIELDS}
    protocol = {
        "recorded_at": datetime.now(timezone.utc).isoformat(), "model": MODEL, "revision": REVISION,
        "seed": SEED, "epochs": EPOCHS, "batch_size": BATCH, "max_length": MAX_LENGTH,
        "encoder_learning_rate": 2e-5, "head_learning_rate": 1e-3, "weight_decay": 0.01,
        "loss": "mean C categorical CE + balanced D CE + BIO CE (O weight 0.1)",
        "selection": "maximize validation 0.5 * C core exact match + 0.5 * D fixed-four-class macro-F1; earliest epoch on tie",
        "threshold": "highest validation answerable recall with at most 5% nonanswerable false acceptance; lowest threshold on tie",
        "train_rows": len(training), "validation_rows": len(validation), "data_sha256": base.sha(data),
        "code_sha256": base.sha(__file__), "exploratory_after_classical_tests": True,
        "external_tests_used_for_hyperparameters": False,
        "note": "One prespecified small-transformer comparison after classical results were known. Reused external tests are not a new independent confirmation.",
    }
    base.write_json(output / "protocol.json", protocol)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, local_files_only=True, use_fast=True)
    encoder = AutoModel.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
    model = Extractor(encoder, labels).to(device)
    before_hash = encoder_hash(model)
    model.encoder.config.save_pretrained(output / "config")
    tokenizer.save_pretrained(output / "config")
    parameters = [{"params": model.encoder.parameters(), "lr": 2e-5}, {"params": list(model.fields.parameters()) + list(model.status.parameters()) + list(model.dates.parameters()), "lr": 1e-3}]
    optimizer = torch.optim.AdamW(parameters, weight_decay=0.01)
    steps = EPOCHS * ((len(training) + BATCH - 1) // BATCH)
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: min((step + 1) / max(1, int(steps * 0.1)), max(0.0, (steps - step) / max(1, int(steps * 0.9)))))
    status_counts = Counter(row["status"] for row in training)
    status_weights = torch.tensor([len(training) / (len(base.LABELS) * status_counts[label]) for label in base.LABELS], dtype=torch.float, device=device)
    tag_weights = torch.tensor([0.1, 1, 1, 1, 1], dtype=torch.float, device=device)
    scaler = torch.amp.GradScaler("cuda", enabled=device == "cuda")
    best, history = -1.0, []
    started = time.perf_counter()
    rng = random.Random(SEED)
    for epoch in range(EPOCHS):
        model.train()
        order = list(range(len(training)))
        rng.shuffle(order)
        losses = []
        for begin in range(0, len(order), BATCH):
            batch = [training[index] for index in order[begin:begin + BATCH]]
            inputs, offsets = encode(batch, tokenizer)
            inputs = {key: value.to(device) for key, value in inputs.items()}
            target_status = torch.tensor([base.LABELS.index(row["status"]) for row in batch], device=device)
            target_dates = torch.tensor([gold_tags(row, item) for row, item in zip(batch, offsets)], device=device)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, dtype=torch.float16, enabled=device == "cuda"):
                field_logits, status_logits, date_logits = model(inputs)
                categorical_losses = []
                for field, values in labels.items():
                    targets = torch.tensor([values.index(str(row["spec"].get(field) or "UNKNOWN")) if row.get("spec") else -100 for row in batch], device=device)
                    if (targets != -100).any():
                        categorical_losses.append(nn.functional.cross_entropy(field_logits[field], targets, ignore_index=-100))
                loss = torch.stack(categorical_losses).mean() if categorical_losses else status_logits.sum() * 0
                loss = loss + nn.functional.cross_entropy(status_logits, target_status, weight=status_weights)
                loss = loss + nn.functional.cross_entropy(date_logits.reshape(-1, len(TAGS)), target_dates.reshape(-1), weight=tag_weights, ignore_index=-100)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            losses.append(float(loss.detach().cpu()))
        predictions = predict(model, tokenizer, labels, validation, device)
        fields = base.spec_metrics(validation, [pred["learned_spec"] for pred in predictions])
        status_f1 = f1_score([row["status"] for row in validation], [pred["learned_status"] for pred in predictions], labels=list(base.LABELS), average="macro", zero_division=0)
        score = 0.5 * fields["core_exact_match"] + 0.5 * status_f1
        record = {"epoch": epoch + 1, "train_loss": float(np.mean(losses)), "validation_C_core_exact": fields["core_exact_match"], "validation_C_full_exact": fields["exact_match"], "validation_D_macro_f1": status_f1, "selection_score": score, "elapsed_seconds": time.perf_counter() - started}
        history.append(record)
        base.write_json(output / "history.json", history)
        print(json.dumps(record), flush=True)
        if score > best:
            best = score
            torch.save({name: tensor.detach().cpu() for name, tensor in model.state_dict().items()}, output / "model.pt")
            base.write_json(output / "labels.json", labels)
            selected_epoch = epoch + 1
    model.load_state_dict(torch.load(output / "model.pt", map_location=device, weights_only=True))
    predictions = predict(model, tokenizer, labels, validation, device)
    thresholds = []
    for threshold in (0.25, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.01):
        accepted = [pred["learned_status"] == "answerable" and pred["status_probabilities"]["answerable"] >= threshold for pred in predictions]
        rates = base.status_metrics(validation, [pred["learned_status"] for pred in predictions], accepted)
        thresholds.append({"threshold": threshold, "unsupported_accept_rate": rates["unsupported_answer_rate_among_nonanswerable"], "answerable_recall": rates["answerable_acceptance_recall"]})
    chosen = max((item for item in thresholds if item["unsupported_accept_rate"] <= 0.05), key=lambda item: (item["answerable_recall"], -item["threshold"]))
    after_hash = encoder_hash(model)
    assert before_hash != after_hash, "The transformer encoder must actually change"
    base.write_json(output / "selection.json", {
        **protocol, "selected_epoch": selected_epoch, "threshold": chosen["threshold"], "threshold_trials": thresholds,
        "model_sha256": base.sha(output / "model.pt"), "encoder_before_sha256": before_hash, "encoder_after_sha256": after_hash,
        "encoder_weights_changed": before_hash != after_hash, "trainable_parameters": sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad),
        "training_seconds": time.perf_counter() - started, "device": torch.cuda.get_device_name() if device == "cuda" else "cpu",
        "frozen_at": datetime.now(timezone.utc).isoformat(),
    })
    print(json.dumps({"trained": str(output), "selected_epoch": selected_epoch, "threshold": chosen["threshold"], "encoder_changed": True}), flush=True)


def evaluate(data, output, split, name, device):
    seed()
    rows = [row for row in base.load_rows(data) if split == "all" or row["split"] == split]
    assert rows
    selection = json.loads((output / "selection.json").read_text())
    assert base.sha(output / "model.pt") == selection["model_sha256"]
    labels = json.loads((output / "labels.json").read_text())
    tokenizer = AutoTokenizer.from_pretrained(output / "config", local_files_only=True)
    encoder = AutoModel.from_config(AutoConfig.from_pretrained(output / "config", local_files_only=True))
    model = Extractor(encoder, labels).to(device)
    model.load_state_dict(torch.load(output / "model.pt", map_location=device, weights_only=True))
    raw = predict(model, tokenizer, labels, rows, device)
    grounder, candidates = base.ClaimGrounder(), base.candidates_for_rules()
    predictions, token_truth, token_predicted = [], [], []
    for row, pred in zip(rows, raw):
        rule_spec, rule_status, unresolved = base.rule_prediction(row, grounder, candidates)
        threshold_accept = pred["learned_status"] == "answerable" and pred["status_probabilities"]["answerable"] >= selection["threshold"]
        issue = base.guard(row, pred["learned_spec"])
        if row.get("spec"):
            for gold, guess in zip(pred.pop("token_gold"), pred.pop("token_predicted")):
                if gold != -100:
                    token_truth.append(gold)
                    token_predicted.append(guess)
        else:
            pred.pop("token_gold")
            pred.pop("token_predicted")
        predictions.append({
            "id": row["id"], "text": row["text"], "source": row.get("source"), "family": row.get("family"),
            "expected_status": row["status"], "expected_spec": row.get("spec"),
            **pred, "threshold_accept": threshold_accept, "constrained_accept": threshold_accept and issue is None,
            "guard_reason": issue, "rule_spec": rule_spec, "rule_status": rule_status, "rule_unresolved": unresolved,
            "status_scoring_valid": not row.get("capability", {}).get("requires_source_context", False),
        })
    status_predictions = [pred["learned_status"] for pred in predictions]
    metrics = {
        "n": len(rows), "split": split, "data_sha256": base.sha(data), "model_sha256": selection["model_sha256"],
        "exploratory_after_classical_tests": True, "test_tuning": False,
        "C": {"trained_hybrid_extractor": base.spec_metrics(rows, [pred["learned_spec"] for pred in predictions]), "production_rules_oracle_candidates": base.spec_metrics(rows, [pred["rule_spec"] for pred in predictions])},
        "D": {
            "trained_raw": base.status_metrics(rows, status_predictions),
            "trained_threshold": base.status_metrics(rows, status_predictions, [pred["threshold_accept"] for pred in predictions]),
            "trained_threshold_and_guards": base.status_metrics(rows, status_predictions, [pred["constrained_accept"] for pred in predictions]),
        },
        "C_date_tagger": {"tokens": len(token_truth), "micro_f1_excluding_O": f1_score(token_truth, token_predicted, labels=[1, 2, 3, 4], average="micro", zero_division=0) if token_truth else None},
        "latency_ms": {"median": float(np.median([pred["inference_ms"] for pred in predictions])), "p95": float(np.percentile([pred["inference_ms"] for pred in predictions], 95)), "kind": "GPU batch wall time per example including tokenization; not isolated request latency"},
        "guard_reasons": dict(Counter(pred["guard_reason"] for pred in predictions if pred["guard_reason"])),
        "limitations": ["One exploratory architecture after classical external scores were known; not fresh independent confirmation.", "Calendar normalization/decoding and guards remain deterministic.", "Full-schema geography annotations retain the known catalog-versus-challenge ontology mismatch.", "No claimed-quantity extraction; no causal identification or historical-vintage inference.", "Pre-verification eligibility is not final factual verdict accuracy."],
    }
    accepted = [pred for pred in predictions if pred["constrained_accept"]]
    comparable = [pred for pred in accepted if pred["expected_status"] == "answerable" and pred["expected_spec"]]
    wrong = sum(any(({"comparison_basis": "point", **pred["expected_spec"]}).get(field) != pred["learned_spec"].get(field) for field in base.CORE_FIELDS) for pred in comparable)
    unsafe = sum(pred["expected_status"] != "answerable" for pred in accepted)
    metrics["C_D_joint"] = {"accepted": len(accepted), "accepted_answerable_with_spec": len(comparable), "wrong_core_spec_among_accepted_answerable": wrong, "unsupported_or_wrong_spec_among_accepted": unsafe + wrong, "unsupported_or_wrong_spec_fraction_among_accepted": (unsafe + wrong) / len(accepted) if accepted else None, "accepted_answerable_without_comparable_spec": len(accepted) - unsafe - len(comparable)}
    if any(not pred["status_scoring_valid"] for pred in predictions):
        metrics["D"] = metrics["C_D_joint"] = None
        metrics["unscored_context_diagnostics"] = {"raw_status_prediction_counts": dict(Counter(status_predictions)), "guarded_acceptances": len(accepted), "reason": "Status annotations require source context omitted from model input. Do not score text-only sufficiency against those contextual labels."}
    base.write_json(output / f"{name}.json", metrics)
    (output / f"{name}-predictions.jsonl").write_text("".join(json.dumps(pred, ensure_ascii=False) + "\n" for pred in predictions), encoding="utf-8")
    print(json.dumps({"report": name, "n": len(rows), "C_core_exact": metrics["C"]["trained_hybrid_extractor"]["core_exact_match"], "D_macro_f1": metrics["D"]["trained_raw"]["macro_f1"] if metrics["D"] else None, "guarded_accept": len(accepted)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("train", "evaluate"))
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--split", default="test")
    parser.add_argument("--report-name", default="evaluation")
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    args = parser.parse_args()
    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable; explicit --device cpu is required")
    if args.stage == "train":
        train(args.data, args.output, args.device)
    else:
        evaluate(args.data, args.output, args.split, args.report_name, args.device)


if __name__ == "__main__":
    main()
