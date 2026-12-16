"""Evaluation metrics (SPEC §7)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def auc(score: np.ndarray, y: np.ndarray) -> float:
    """Rank AUC (ties count half); NaN when only one class or no scores."""
    s = np.asarray(score, float)
    y = np.asarray(y, bool)
    ok = ~np.isnan(s)
    s, y = s[ok], y[ok]
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        return float("nan")
    ranks = pd.Series(s).rank().to_numpy()
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def auc_within(score: np.ndarray, y: np.ndarray, group: np.ndarray) -> float:
    """Pair-weighted AUC over pairs that share `group` (e.g. the same origin year)."""
    num = den = 0.0
    for g in pd.unique(group):
        m = group == g
        a = auc(score[m], y[m])
        if np.isnan(a):
            continue
        pairs = y[m].sum() * (~y[m]).sum()
        num += a * pairs
        den += pairs
    return num / den if den else float("nan")


def brier(p: np.ndarray, y: np.ndarray) -> float:
    p = np.asarray(p, float)
    ok = ~np.isnan(p)
    return float(np.mean((p[ok] - np.asarray(y, float)[ok]) ** 2))


def calibration(p: np.ndarray, y: np.ndarray, bins: int = 10) -> pd.DataFrame:
    """Mean predicted vs realised rate by quantile bin of predicted probability."""
    d = pd.DataFrame({"p": p, "y": np.asarray(y, float)}).dropna()
    d["bin"] = pd.qcut(d["p"].rank(method="first"), min(bins, len(d)), labels=False)
    return d.groupby("bin").agg(n=("y", "size"), predicted=("p", "mean"), realised=("y", "mean")).reset_index()


def top_decile_capture(score: np.ndarray, y: np.ndarray, group: np.ndarray) -> float:
    """Share of onsets whose score was in the top 10% of its group (origin year)."""
    d = pd.DataFrame({"s": score, "y": np.asarray(y, bool), "g": group}).dropna()
    d["top"] = d.groupby("g")["s"].rank(pct=True, ascending=True) > 0.9
    return float(d.loc[d["y"], "top"].mean()) if d["y"].any() else float("nan")


def crps_samples(samples: np.ndarray, obs: float) -> float:
    """CRPS from an ensemble: E|X − y| − ½ E|X − X'| (energy form, O(n log n) via sorting)."""
    x = np.sort(np.asarray(samples, float)[~np.isnan(samples)])
    n = len(x)
    if n == 0 or np.isnan(obs):
        return float("nan")
    term1 = np.mean(np.abs(x - obs))
    i = np.arange(1, n + 1)
    term2 = np.sum((2 * i - n - 1) * x) / (n * n)
    return float(term1 - term2)


def interval_hit(samples: np.ndarray, obs: float, level: float) -> float:
    """1 if obs lies within the central `level` interval of the samples, 0 otherwise, NaN if undefined."""
    x = np.asarray(samples, float)
    x = x[~np.isnan(x)]
    if not len(x) or np.isnan(obs):
        return float("nan")
    lo, hi = np.quantile(x, [(1 - level) / 2, (1 + level) / 2])
    return float(lo <= obs <= hi)


def pit(samples: np.ndarray, obs: float) -> float:
    """Probability integral transform: share of samples below the observation (uniform if calibrated)."""
    x = np.asarray(samples, float)
    x = x[~np.isnan(x)]
    if not len(x) or np.isnan(obs):
        return float("nan")
    return float((x < obs).mean() + 0.5 * (x == obs).mean())
