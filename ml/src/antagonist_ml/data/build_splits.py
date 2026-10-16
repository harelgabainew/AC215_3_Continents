"""Hold out complete wording/date families before any embedding or training."""

from collections import Counter
from antagonist_ml.data.dataset import content_hash
from antagonist_ml.inference.grounding import normalize_subject


def split_for_family(index):
    return "train" if index < 8 else "validation" if index < 10 else "test"


def audit_splits(examples):
    families, subjects, texts, evidence = {}, {}, {}, {}
    ids = set()
    for row in examples:
        if row.example_id in ids:
            raise ValueError("Duplicate example ID")
        ids.add(row.example_id)
        keys = [
            (families, row.family_id),
            (subjects, normalize_subject(row.subject)),
            (texts, " ".join(row.text.lower().split())),
        ]
        if row.observations:
            keys.append(
                (
                    evidence,
                    tuple(sorted((o.series_id, o.date) for o in row.observations)),
                )
            )
        for mapping, key in keys:
            if key in mapping and mapping[key] != row.split:
                raise ValueError("Family, wording or evidence leaks across splits")
            mapping[key] = row.split
    partitions = {
        split: [r for r in examples if r.split == split]
        for split in ("train", "validation", "test")
    }
    if any(not rows for rows in partitions.values()):
        raise ValueError("All three splits must be nonempty")
    labels = {r.expected_series for r in partitions["train"]}
    if any({r.expected_series for r in rows} != labels for rows in partitions.values()):
        raise ValueError("Every class must appear in every split")
    return {
        split: {
            "count": len(rows),
            "families": len({r.family_id for r in rows}),
            "unique_subjects": len({normalize_subject(r.subject) for r in rows}),
            "labels": dict(Counter(r.expected_series for r in rows)),
            "sha256": content_hash([r.model_dump(mode="json") for r in rows]),
        }
        for split, rows in partitions.items()
    }
