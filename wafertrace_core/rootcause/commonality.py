"""Commonality analysis: which tool / chamber / officer / branch is over-represented
among failing entities?

For each candidate value we build a 2x2 table:

                    touched it   didn't
    failing             a          c
    passing             b          d

Lift = fail rate among entities that touched it / overall fail rate.
A one-sided Fisher exact test gives a p-value; Benjamini-Hochberg turns the
p-values into q-values because we test hundreds of candidates at once.
"""
from __future__ import annotations

import pandas as pd
from scipy.stats import false_discovery_control, fisher_exact


def commonality(
    df: pd.DataFrame,
    entity_col: str,
    label_col: str,
    candidate_cols: list[str],
    min_support: int = 3,
) -> pd.DataFrame:
    """df: one row per (entity, attributes). Works for lots x steps or one row per borrower."""
    status = df.groupby(entity_col)[label_col].max().astype(bool)
    failing = set(status[status].index)
    n_fail, n_total = len(failing), len(status)
    n_pass = n_total - n_fail
    base_rate = n_fail / n_total if n_total else 0.0

    rows = []
    for col in candidate_cols:
        for value, ids in df.groupby(col)[entity_col]:
            ids = set(ids)
            a = len(ids & failing)
            b = len(ids) - a
            if a + b < min_support:
                continue
            c, d = n_fail - a, n_pass - b
            _, p = fisher_exact([[a, b], [c, d]], alternative="greater")
            rate = a / (a + b)
            rows.append({
                "attribute": col, "value": value, "n_entities": a + b, "n_failing": a,
                "fail_rate": round(rate, 3), "base_rate": round(base_rate, 3),
                "lift": round(rate / base_rate, 2) if base_rate else float("nan"), "p_value": p,
            })

    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["q_value"] = false_discovery_control(out["p_value"].to_numpy())
    return out.sort_values(["q_value", "lift"], ascending=[True, False]).reset_index(drop=True)