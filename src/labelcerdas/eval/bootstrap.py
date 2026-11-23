"""Product-level cluster bootstrap CIs and paired Wilcoxon signed-rank test (PRD §9.1, §9.4)."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TypeVar

import numpy as np

T = TypeVar("T")


@dataclass(frozen=True)
class BootstrapCI:
    estimate: float
    ci_low: float
    ci_high: float
    n_products: int
    n_resamples: int


@dataclass(frozen=True)
class WilcoxonResult:
    statistic: float
    p_value: float
    n_nonzero: int
    median_diff: float


def product_bootstrap_ci(
    items: Sequence[T],
    product_ids: Sequence[str],
    metric_fn: Callable[[Sequence[T]], float],
    *,
    n_resamples: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
) -> BootstrapCI:
    """Cluster bootstrap resampling `product_id` groups with replacement (PRD §9.4)."""
    if len(items) != len(product_ids):
        raise ValueError("Panjang items dan product_ids harus sama.")
    if not items:
        return BootstrapCI(0.0, 0.0, 0.0, 0, n_resamples)

    point = float(metric_fn(items))
    groups: dict[str, list[T]] = {}
    for item, pid in zip(items, product_ids, strict=True):
        groups.setdefault(pid, []).append(item)
    keys = sorted(groups)
    n_prod = len(keys)
    if n_prod < 2 or n_resamples <= 0:
        return BootstrapCI(point, point, point, n_prod, n_resamples)

    rng = np.random.default_rng(seed)
    vals = np.empty(n_resamples, dtype=np.float64)
    for b in range(n_resamples):
        picked = rng.integers(0, n_prod, size=n_prod)
        sample: list[T] = []
        for idx in picked:
            sample.extend(groups[keys[int(idx)]])
        vals[b] = float(metric_fn(sample))

    lo = float(np.percentile(vals, 100.0 * (alpha / 2.0)))
    hi = float(np.percentile(vals, 100.0 * (1.0 - alpha / 2.0)))
    return BootstrapCI(
        estimate=point,
        ci_low=lo,
        ci_high=hi,
        n_products=n_prod,
        n_resamples=n_resamples,
    )


def wilcoxon_signed_rank(a: Sequence[float], b: Sequence[float]) -> WilcoxonResult:
    """Two-sided paired Wilcoxon signed-rank test (normal approximation with tie correction)."""
    if len(a) != len(b):
        raise ValueError("Panjang sampel berpasangan harus sama.")
    diffs = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    nonzero = diffs[diffs != 0.0]
    n = len(nonzero)
    if n == 0:
        return WilcoxonResult(statistic=0.0, p_value=1.0, n_nonzero=0, median_diff=0.0)

    abs_d = np.abs(nonzero)
    order = np.argsort(abs_d)
    sorted_abs = abs_d[order]
    ranks = np.empty(n, dtype=np.float64)
    tie_correction = 0.0
    i = 0
    while i < n:
        j = i + 1
        while j < n and sorted_abs[j] == sorted_abs[i]:
            j += 1
        avg_rank = 0.5 * (i + 1 + j)
        ranks[order[i:j]] = avg_rank
        t = j - i
        if t > 1:
            tie_correction += t * (t * t - 1)
        i = j

    w_plus = float(ranks[nonzero > 0].sum())
    w_minus = float(ranks[nonzero < 0].sum())
    w_stat = min(w_plus, w_minus)

    mean_w = n * (n + 1) / 4.0
    var_w = (n * (n + 1) * (2 * n + 1) - 0.5 * tie_correction) / 24.0
    if var_w <= 0.0:
        p_val = 1.0
    else:
        z = (abs(w_stat - mean_w) - 0.5) / math.sqrt(var_w)
        z = max(0.0, z)
        p_val = math.erfc(z / math.sqrt(2.0))

    return WilcoxonResult(
        statistic=w_stat,
        p_value=float(min(1.0, max(0.0, p_val))),
        n_nonzero=n,
        median_diff=float(np.median(diffs)),
    )
