"""Grids: wafer maps (fab) and borrower x month repayment heatmaps (microfinance)."""
from __future__ import annotations

import numpy as np
import pandas as pd

# WM-811K encoding: 0 = off the wafer, 1 = good die, 2 = failing die
OFF_WAFER, PASS, FAIL = 0, 1, 2


def fail_mask(wafer) -> np.ndarray:
    return (np.asarray(wafer) == FAIL).astype(np.float32)


def resize_nearest(grid, size: int = 32) -> np.ndarray:
    """WM-811K wafers come in many shapes; a CNN needs one fixed size."""
    g = np.asarray(grid)
    h, w = g.shape
    rows = (np.arange(size) * h / size).astype(int)
    cols = (np.arange(size) * w / size).astype(int)
    return g[np.ix_(rows, cols)]


def radial_profile(wafer, bins: int = 5) -> np.ndarray:
    """Fail rate in rings from center (index 0) to edge (index -1).

    High at the end -> edge-ring. High at the start -> center. This is the kind of
    feature yield engineers reason with before any deep learning.
    """
    g = np.asarray(wafer)
    h, w = g.shape
    yy, xx = np.indices(g.shape)
    r = np.hypot(yy - (h - 1) / 2, xx - (w - 1) / 2)
    on_wafer = g != OFF_WAFER
    r_max = r[on_wafer].max() if on_wafer.any() else 1.0
    ring = np.minimum((r / (r_max or 1.0) * bins).astype(int), bins - 1)

    profile = np.full(bins, np.nan)
    for b in range(bins):
        selected = on_wafer & (ring == b)
        if selected.any():
            profile[b] = (g[selected] == FAIL).mean()
    return profile


def repayment_grid(repayments: pd.DataFrame, row="borrower_id", col="month", value="days_late") -> pd.DataFrame:
    return repayments.pivot_table(index=row, columns=col, values=value, aggfunc="max")