"""Accuracy, source-cluster bootstrap, and generator contrasts adjusted for source and class by intensity."""
import itertools

import numpy as np

GENERATORS = ("claude", "deepseek", "gpt", "nova")
PAIRS = tuple(itertools.combinations(GENERATORS, 2))


def cluster_bootstrap_mean(y, clusters, n_resamples=10_000, seed=0):
    """Mean of y with a percentile interval from resampling whole clusters."""
    y = np.asarray(y, float)
    ids, inv = np.unique(clusters, return_inverse=True)
    sums = np.bincount(inv, weights=y, minlength=len(ids))
    counts = np.bincount(inv, minlength=len(ids)).astype(float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(ids), size=(n_resamples, len(ids)))
    boot = sums[draws].sum(1) / counts[draws].sum(1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"mean": float(y.mean()), "lo": float(lo), "hi": float(hi), "n": int(len(y)), "clusters": int(len(ids)),
            "se": float(boot.std(ddof=1))}


def row_bootstrap_se(y, n_resamples=10_000, seed=0):
    y = np.asarray(y, float)
    rng = np.random.default_rng(seed)
    return float(y[rng.integers(0, len(y), size=(n_resamples, len(y)))].mean(1).std(ddof=1))


def _design(gen, source, stratum):
    """Columns: generator dummies (claude is the reference), source dummies, stratum dummies (first dropped)."""
    g = np.array([[1.0 if x == k else 0.0 for k in GENERATORS[1:]] for x in gen])
    s_ids, s_inv = np.unique(source, return_inverse=True)
    t_ids, t_inv = np.unique(stratum, return_inverse=True)
    S = np.eye(len(s_ids))[s_inv]
    T = np.eye(len(t_ids))[t_inv][:, 1:]
    return np.hstack([g, S, T])


def generator_effects(y, gen, source, stratum):
    """Least-squares generator effects (points relative to claude) with source and stratum fixed effects."""
    X = _design(gen, source, stratum)
    beta, *_ = np.linalg.lstsq(X, np.asarray(y, float), rcond=None)
    eff = {"claude": 0.0}
    eff.update({k: float(beta[i]) for i, k in enumerate(GENERATORS[1:])})
    return eff


def pair_diffs(eff):
    return {f"{a}-{b}": eff[a] - eff[b] for a, b in PAIRS}


def generator_contrast(y, gen, source, stratum, n_resamples=10_000, seed=0):
    """Six pairwise generator gaps, marginal and simultaneous 95% intervals from a source-cluster bootstrap."""
    y, gen, source, stratum = map(np.asarray, (y, gen, source, stratum))
    point = pair_diffs(generator_effects(y, gen, source, stratum))
    ids = np.unique(source)
    idx_by = {s: np.flatnonzero(source == s) for s in ids}
    rng = np.random.default_rng(seed)
    keys = list(point)
    boot = np.empty((n_resamples, len(keys)))
    for b in range(n_resamples):
        pick = rng.integers(0, len(ids), size=len(ids))
        rows = np.concatenate([idx_by[ids[j]] for j in pick])
        relabel = np.concatenate([np.full(len(idx_by[ids[j]]), k) for k, j in enumerate(pick)])
        d = pair_diffs(generator_effects(y[rows], gen[rows], relabel, stratum[rows]))
        boot[b] = [d[k] for k in keys]
    pt = np.array([point[k] for k in keys])
    sd = boot.std(0, ddof=1)
    sd[sd == 0] = np.inf
    crit = np.percentile(np.max(np.abs(boot - pt) / sd, axis=1), 95)
    out = {}
    for i, k in enumerate(keys):
        lo, hi = np.percentile(boot[:, i], [2.5, 97.5])
        out[k] = {"gap": float(pt[i]), "lo": float(lo), "hi": float(hi), "se": float(sd[i]),
                  "sim_lo": float(pt[i] - crit * sd[i]), "sim_hi": float(pt[i] + crit * sd[i])}
    largest = max(keys, key=lambda k: abs(point[k]))
    abs_max = np.max(np.abs(boot), axis=1)
    lo, hi = np.percentile(abs_max, [2.5, 97.5])
    return {"pairs": out, "largest_pair": largest, "largest_abs_gap": float(abs(point[largest])),
            "largest_abs_gap_boot_lo": float(lo), "largest_abs_gap_boot_hi": float(hi),
            "sim_crit": float(crit), "n_rows": int(len(y)), "n_sources": int(len(ids)), "n_resamples": n_resamples}


def decision(contrast, margin):
    """Generator dependence if any simultaneous interval excludes 0; no dependence if all lie inside +-margin."""
    p = contrast["pairs"].values()
    if any(v["sim_lo"] > 0 or v["sim_hi"] < 0 for v in p):
        return "generator dependence"
    if all(v["sim_lo"] > -margin and v["sim_hi"] < margin for v in p):
        return "no dependence beyond margin"
    return "inconclusive"
