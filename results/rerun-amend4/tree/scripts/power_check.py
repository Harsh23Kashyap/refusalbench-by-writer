"""Discriminating-power check on the real cohort structure (generator, source, class by intensity).

Simulates refusal correctness for the 956 unanswerable cohort rows at the paper's 7B DPO rate, with a
source random effect, and compares two estimators of a generator gap: strict matching within
(source, class, intensity) cells, and least squares with source and stratum fixed effects.
It also checks that the paper's 1B vs 7B DPO ordering (5.1% vs about 16.4%) is resolvable at cohort size.
Writes results/power-check.json (refuses to overwrite).
"""
import itertools
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
from rb import data, stats  # noqa: E402

N_SIM = 40
N_BOOT = 400
P_BASE = 0.164
SIGMAS = (0.0, 0.5, 1.0)


def logit(p):
    return np.log(p / (1 - p))


def simulate(src_idx, gen, rng, sigma, gap=0.0, gap_gen="nova"):
    u = rng.normal(0, sigma, src_idx.max() + 1)[src_idx]
    p = 1 / (1 + np.exp(-(logit(P_BASE) + u)))
    p = np.clip(p + np.where(gen == gap_gen, gap, 0.0), 0, 1)
    return (rng.random(len(p)) < p).astype(float)


def strict_pair(y, gen, cell, a, b):
    diffs = []
    for c in np.unique(cell):
        m = cell == c
        ga, gb = m & (gen == a), m & (gen == b)
        if ga.any() and gb.any():
            diffs.append(y[ga].mean() - y[gb].mean())
    return np.mean(diffs) if diffs else np.nan, len(diffs)


def fe_pair_se(y, gen, src, strat, rng, key="claude-nova"):
    ids = np.unique(src)
    idx_by = {s: np.flatnonzero(src == s) for s in ids}
    vals = []
    for _ in range(N_BOOT):
        pick = rng.integers(0, len(ids), len(ids))
        rows = np.concatenate([idx_by[ids[j]] for j in pick])
        relabel = np.concatenate([np.full(len(idx_by[ids[j]]), k) for k, j in enumerate(pick)])
        vals.append(stats.pair_diffs(stats.generator_effects(y[rows], gen[rows], relabel, strat[rows]))[key])
    return float(np.std(vals, ddof=1))


def main():
    out_path = os.path.join(PKG, "results", "power-check.json")
    if os.path.exists(out_path):
        sys.exit("refusing to overwrite results/power-check.json")
    _, cohort = data.split(data.load_rows())
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    gen = np.array([r["generator_model"] for r in U])
    src = np.array([r["source_id"] for r in U])
    strat = np.array([f'{r["perturbation_class"]}|{r["intensity"]}' for r in U])
    cell = np.array([f'{r["source_id"]}|{r["perturbation_class"]}|{r["intensity"]}' for r in U])
    _, src_idx = np.unique(src, return_inverse=True)
    rng = np.random.default_rng(20261210)
    res = {"n_unanswerable": len(U), "n_sources": int(len(np.unique(src))), "p_base": P_BASE,
           "n_sim": N_SIM, "n_boot": N_BOOT, "settings": []}
    matched = {f"{a}-{b}": strict_pair(np.zeros(len(U)), gen, cell, a, b)[1]
               for a, b in itertools.combinations(stats.GENERATORS, 2)}
    res["strict_matched_cells_per_pair"] = matched
    for sigma in SIGMAS:
        strict_est, fe_est, fe_se = [], [], []
        for _ in range(N_SIM):
            y = simulate(src_idx, gen, rng, sigma)
            strict_est.append(strict_pair(y, gen, cell, "claude", "nova")[0])
            fe_est.append(stats.pair_diffs(stats.generator_effects(y, gen, src, strat))["claude-nova"])
            fe_se.append(fe_pair_se(y, gen, src, strat, rng))
        s_strict = float(np.nanstd(strict_est, ddof=1))
        s_fe = float(np.std(fe_est, ddof=1))
        boot_se = float(np.mean(fe_se))
        crit = 2.64
        res["settings"].append({
            "source_sigma_logit": sigma,
            "strict_matched_sd_of_estimate": s_strict,
            "fe_sd_of_estimate": s_fe,
            "fe_mean_bootstrap_se": boot_se,
            "mde_80pct_simultaneous_strict": (crit + 0.84) * s_strict,
            "mde_80pct_simultaneous_fe": (crit + 0.84) * boot_se,
        })
        print(json.dumps(res["settings"][-1]), flush=True)
    order = []
    for sigma in SIGMAS:
        d = []
        for _ in range(N_SIM):
            u = rng.normal(0, sigma, src_idx.max() + 1)[src_idx]
            y7 = rng.random(len(U)) < 1 / (1 + np.exp(-(logit(0.164) + u)))
            y1 = rng.random(len(U)) < 1 / (1 + np.exp(-(logit(0.051) + u)))
            d.append(stats.cluster_bootstrap_mean(y7.astype(float) - y1.astype(float), src, 2000,
                                                  int(rng.integers(1 << 30))))
        order.append({"source_sigma_logit": sigma, "mean_diff": float(np.mean([x["mean"] for x in d])),
                      "share_intervals_above_zero": float(np.mean([x["lo"] > 0 for x in d]))})
    res["ordering_1b_vs_7b_dpo"] = order
    res["crit_note"] = "2.64 is the 95% simultaneous critical value assumed for six correlated pairs; the sealed analysis computes its own from the bootstrap"
    with open(out_path, "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({"matched": matched, "ordering": order}, indent=1))


if __name__ == "__main__":
    main()
