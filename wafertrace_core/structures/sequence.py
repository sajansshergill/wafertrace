"""Sequences: sensor readings over a run (fab), payment history over months (microfinance)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def to_sequences(df: pd.DataFrame, entity_col: str, time_col: str, value_col: str) -> dict[str, np.ndarray]:
    return {
        key: group.sort_values(time_col)[value_col].to_numpy(dtype=float)
        for key, group in df.groupby(entity_col)
    }


def pad(seqs: dict[str, np.ndarray], maxlen: int | None = None, value: float = 0.0):
    """Equal-length matrix for models. Keeps the most recent `maxlen` steps."""
    keys = list(seqs)
    maxlen = maxlen or max(len(s) for s in seqs.values())
    arr = np.full((len(keys), maxlen), value, dtype=float)
    for i, key in enumerate(keys):
        s = seqs[key][-maxlen:]
        arr[i, : len(s)] = s
    return keys, arr


def summarize(seq) -> dict:
    s = np.asarray(seq, dtype=float)
    slope = float(np.polyfit(np.arange(len(s)), s, 1)[0]) if len(s) > 1 else 0.0
    return {"mean": s.mean(), "std": s.std(), "max": s.max(), "last": s[-1], "slope": slope}


def features(seqs: dict[str, np.ndarray], first_n: int | None = None) -> pd.DataFrame:
    """first_n=3 -> features from the first 3 steps only (early-warning prediction)."""
    return pd.DataFrame({k: summarize(v[:first_n] if first_n else v) for k, v in seqs.items()}).T