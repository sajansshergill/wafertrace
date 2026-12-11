"""Small models that run without a GPU and without downloaded Kaggle files.

Wafer maps are synthetic stand-ins for WM-811K patterns. Sensor runs are
synthetic stand-ins for SECOM. Delinquency uses the synthetic portfolio.
When real files exist under data/raw they can be swapped in later; the
feature code is the same shape.
"""
from __future__ import annotations

import numpy as np

from wafertrace_core.structures.grid import FAIL, OFF_WAFER, PASS, radial_profile, resize_nearest

PATTERNS = ["none", "center", "donut", "edge-ring", "scratch", "random", "loc", "edge-loc"]


def _blank_wafer(rng: np.random.Generator, size: int = 32) -> np.ndarray:
    yy, xx = np.indices((size, size))
    cy = cx = (size - 1) / 2
    radius = size / 2 - 1.2
    wafer = np.full((size, size), OFF_WAFER, dtype=np.int8)
    wafer[np.hypot(yy - cy, xx - cx) <= radius] = PASS
    return wafer


def make_wafer(pattern: str, rng: np.random.Generator, size: int = 32) -> np.ndarray:
    wafer = _blank_wafer(rng, size)
    yy, xx = np.indices((size, size))
    cy = cx = (size - 1) / 2
    r = np.hypot(yy - cy, xx - cx)
    on = wafer == PASS
    if pattern == "center":
        wafer[on & (r < size * 0.16)] = FAIL
    elif pattern == "donut":
        wafer[on & (r > size * 0.14) & (r < size * 0.28)] = FAIL
    elif pattern == "edge-ring":
        wafer[on & (r > size * 0.34)] = FAIL
    elif pattern == "scratch":
        angle = rng.uniform(0, np.pi)
        dist = np.abs((yy - cy) * np.cos(angle) - (xx - cx) * np.sin(angle))
        wafer[on & (dist < 1.15)] = FAIL
    elif pattern == "random":
        wafer[on & (rng.random(wafer.shape) < 0.12)] = FAIL
    elif pattern == "loc":
        cx0, cy0 = rng.uniform(8, 24, size=2)
        wafer[on & (np.hypot(yy - cy0, xx - cx0) < 4.2)] = FAIL
    elif pattern == "edge-loc":
        ang = rng.uniform(0, 2 * np.pi)
        cx0 = cx + np.cos(ang) * size * 0.32
        cy0 = cy + np.sin(ang) * size * 0.32
        wafer[on & (np.hypot(yy - cy0, xx - cx0) < 4.5)] = FAIL
    noise = on & (rng.random(wafer.shape) < 0.015)
    wafer[noise] = FAIL
    return wafer


def wafer_features(wafer: np.ndarray) -> np.ndarray:
    g = resize_nearest(wafer, 32)
    profile = np.nan_to_num(radial_profile(g, bins=6), nan=0.0)
    on = g != OFF_WAFER
    fail = g == FAIL
    h, w = g.shape
    yy, xx = np.indices(g.shape)
    r = np.hypot(yy - (h - 1) / 2, xx - (w - 1) / 2)
    rmax = r[on].max() if on.any() else 1.0
    center = on & (r < 0.35 * rmax)
    edge = on & (r > 0.72 * rmax)
    row_density = fail.sum(axis=1).max() / max(w, 1)
    col_density = fail.sum(axis=0).max() / max(h, 1)
    return np.array(
        [
            fail[on].mean() if on.any() else 0.0,
            fail[center].mean() if center.any() else 0.0,
            fail[edge].mean() if edge.any() else 0.0,
            row_density,
            col_density,
            *profile.tolist(),
        ],
        dtype=float,
    )


def _standardize(train: np.ndarray, other: np.ndarray | None = None):
    mean = train.mean(axis=0)
    std = train.std(axis=0)
    std[std < 1e-6] = 1.0
    train_z = (train - mean) / std
    if other is None:
        return train_z, mean, std
    return train_z, (other - mean) / std, mean, std


def fit_softmax(X: np.ndarray, y: np.ndarray, n_classes: int, steps: int = 500, lr: float = 0.25):
    n, d = X.shape
    W = np.zeros((d, n_classes))
    b = np.zeros(n_classes)
    Y = np.eye(n_classes)[y]
    for _ in range(steps):
        logits = X @ W + b
        logits -= logits.max(axis=1, keepdims=True)
        exp = np.exp(logits)
        probs = exp / exp.sum(axis=1, keepdims=True)
        grad = (probs - Y) / n
        W -= lr * (X.T @ grad)
        b -= lr * grad.sum(axis=0)
    return W, b


def predict_softmax(X: np.ndarray, W: np.ndarray, b: np.ndarray) -> np.ndarray:
    logits = X @ W + b
    return logits.argmax(axis=1)


def fit_logistic(X: np.ndarray, y: np.ndarray, steps: int = 400, lr: float = 0.3):
    n, d = X.shape
    w = np.zeros(d)
    b = 0.0
    y = y.astype(float)
    for _ in range(steps):
        z = X @ w + b
        p = 1 / (1 + np.exp(-np.clip(z, -30, 30)))
        err = p - y
        w -= lr * (X.T @ err) / n
        b -= lr * err.mean()
    return w, b


def predict_logistic(X: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    p = 1 / (1 + np.exp(-np.clip(X @ w + b, -30, 30)))
    return (p >= 0.5).astype(int)


def _accuracy(y_true, y_pred) -> float:
    return float((np.asarray(y_true) == np.asarray(y_pred)).mean())


def train_wafer_model(n_per_class: int = 80, seed: int = 3) -> dict:
    rng = np.random.default_rng(seed)
    X, y = [], []
    for idx, pattern in enumerate(PATTERNS):
        for _ in range(n_per_class):
            X.append(wafer_features(make_wafer(pattern, rng)))
            y.append(idx)
    X = np.vstack(X)
    y = np.asarray(y)
    order = rng.permutation(len(y))
    X, y = X[order], y[order]
    cut = int(0.75 * len(y))
    Xtr, Xte = X[:cut], X[cut:]
    ytr, yte = y[:cut], y[cut:]
    Xtr_z, Xte_z, _, _ = _standardize(Xtr, Xte)
    W, b = fit_softmax(Xtr_z, ytr, len(PATTERNS))
    pred = predict_softmax(Xte_z, W, b)
    confusion = np.zeros((len(PATTERNS), len(PATTERNS)), dtype=int)
    for t, p in zip(yte, pred):
        confusion[t, p] += 1
    return {
        "name": "wafer-pattern",
        "accuracy": round(_accuracy(yte, pred), 3),
        "n_train": int(len(ytr)),
        "n_test": int(len(yte)),
        "labels": PATTERNS,
        "confusion": confusion.tolist(),
        "source": "synthetic WM-811K-style wafer maps",
    }


def train_secom_model(n: int = 400, seed: int = 5) -> dict:
    rng = np.random.default_rng(seed)
    # A drifting sensor raises fail risk, standing in for a SECOM channel.
    drift = rng.normal(0, 1, size=n)
    noise = rng.normal(0, 1, size=(n, 6))
    y = ((drift + rng.normal(0, 0.6, size=n)) > 0.85).astype(int)
    X = np.column_stack([drift, noise])
    order = rng.permutation(n)
    X, y = X[order], y[order]
    cut = int(0.75 * n)
    Xtr, Xte, ytr, yte = X[:cut], X[cut:], y[:cut], y[cut:]
    Xtr_z, Xte_z, _, _ = _standardize(Xtr, Xte)
    w, b = fit_logistic(Xtr_z, ytr)
    pred = predict_logistic(Xte_z, w, b)
    return {
        "name": "secom-pass-fail",
        "accuracy": round(_accuracy(yte, pred), 3),
        "fail_rate": round(float(y.mean()), 3),
        "n_train": int(len(ytr)),
        "n_test": int(len(yte)),
        "source": "synthetic SECOM-style sensor runs",
    }


def train_delinquency_model(portfolio, seed: int = 9) -> dict:
    from wafertrace_core.structures.sequence import features, to_sequences

    long_rows = []
    labels = {}
    for rec in portfolio.to_dict("records"):
        labels[rec["borrower_id"]] = int(rec["late"])
        for month, days in enumerate(rec["days_late"], start=1):
            long_rows.append({"borrower_id": rec["borrower_id"], "month": month, "days_late": days})
    import pandas as pd

    long_df = pd.DataFrame(long_rows)
    seqs = to_sequences(long_df, "borrower_id", "month", "days_late")
    feat = features(seqs, first_n=3)
    ids = list(feat.index)
    X = feat[["mean", "std", "max", "last", "slope"]].to_numpy(dtype=float)
    y = np.array([labels[i] for i in ids])
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(y))
    X, y = X[order], y[order]
    cut = int(0.75 * len(y))
    Xtr, Xte, ytr, yte = X[:cut], X[cut:], y[:cut], y[cut:]
    Xtr_z, Xte_z, _, _ = _standardize(Xtr, Xte)
    w, b = fit_logistic(Xtr_z, ytr)
    pred = predict_logistic(Xte_z, w, b)
    return {
        "name": "early-delinquency",
        "accuracy": round(_accuracy(yte, pred), 3),
        "late_rate": round(float(y.mean()), 3),
        "n_train": int(len(ytr)),
        "n_test": int(len(yte)),
        "source": "first three repayment months of the synthetic portfolio",
    }


def train_all(portfolio=None) -> dict:
    from domains.microfinance.generate_notes import generate_portfolio

    portfolio = generate_portfolio() if portfolio is None else portfolio
    return {
        "wafer": train_wafer_model(),
        "secom": train_secom_model(),
        "delinquency": train_delinquency_model(portfolio),
    }
