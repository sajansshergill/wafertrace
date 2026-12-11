"""Score extractors against gold labels, per field, with error buckets.

Outcomes per (record, field):
  tp           gold and prediction agree (and gold is set)
  missed       gold set, nothing predicted
  wrong_value  both set, they differ (counts as a false positive AND a false negative)
  spurious     nothing in gold, something predicted
"""
from __future__ import annotations

from collections import Counter

import pandas as pd


def outcome(gold, pred) -> str:
    if gold is None and pred is None:
        return "tn"
    if gold == pred:
        return "tp"
    if gold is None:
        return "spurious"
    if pred is None:
        return "missed"
    return "wrong_value"


def _metrics(c: Counter) -> dict:
    tp = c["tp"]
    fp = c["spurious"] + c["wrong_value"]
    fn = c["missed"] + c["wrong_value"]
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "tp": tp, "missed": c["missed"], "wrong_value": c["wrong_value"], "spurious": c["spurious"],
        "precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3),
    }


def score(gold: list[dict], pred: list[dict], fields) -> pd.DataFrame:
    rows, total = {}, Counter()
    for field in fields:
        c = Counter(outcome(g.get(field), p.get(field)) for g, p in zip(gold, pred, strict=True))
        rows[field] = _metrics(c)
        total += c
    rows["ALL"] = _metrics(total)  # micro-average across fields
    return pd.DataFrame(rows).T


def compare(gold: list[dict], preds_by_method: dict[str, list[dict]], fields) -> pd.DataFrame:
    """F1 per field, one column per method."""
    return pd.DataFrame({m: score(gold, p, fields)["f1"] for m, p in preds_by_method.items()})


def error_log(gold: list[dict], pred: list[dict], texts: list[str], fields) -> pd.DataFrame:
    """Every mistake, with the text, so you can read WHY a method fails."""
    rows = []
    for text, g, p in zip(texts, gold, pred, strict=True):
        for field in fields:
            kind = outcome(g.get(field), p.get(field))
            if kind not in ("tp", "tn"):
                rows.append({"field": field, "error": kind, "gold": g.get(field), "pred": p.get(field), "text": text})
    return pd.DataFrame(rows)