"""AMENDMENT-4 item 3: coverage of the sealed simultaneous intervals by parametric simulation.

The sealed pooled contrast (OLMo-2-7B-DPO, two runs averaged, first judge, 956 rows) is refitted; outcomes
are redrawn row by row as the mean of two Bernoulli draws with probability p, where p is the fitted additive
model (generator, source and class-by-intensity effects) clipped to [0.005, 0.995]:
  null      generator effects set to 0
  observed  generator effects at the sealed estimates
The true gaps are the least-squares generator gaps of p itself on the same design. Each simulated data set
gets the sealed procedure (stats.generator_contrast) with B source-cluster resamples. Reported: share of
data sets whose six simultaneous intervals all cover the true gaps, per-pair coverage, and under the null
the share that the sealed decision rule calls "generator dependence".
Writes results/amend-4/coverage.json and coverage-progress.jsonl; refuses to overwrite the result.
AMEND4_RUN, AMEND4_SIMS and AMEND4_B override the run directory and sizes for smoke tests only.
"""
import json
import os
import sys
import time

os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402
from multiprocessing import Pool  # noqa: E402

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
from prt.integrity import append_progress, open_new  # noqa: E402
from rb import data, stats  # noqa: E402

R1 = os.path.join(PKG, "results", "amend-1")
RUN = os.environ.get("AMEND4_RUN", os.path.join(PKG, "results", "amend-4"))
SIMS = int(os.environ.get("AMEND4_SIMS", "400"))
B = int(os.environ.get("AMEND4_B", "1000"))
WORKERS = 6
STREAM = 20261214
MARGIN = 0.10


def by_id(path):
    with open(path) as f:
        return {j["id"]: j for j in map(json.loads, f)}


def setup():
    rows = data.load_rows()
    _, cohort = data.split(rows)
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    q = [by_id(f"{R1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)]
    y = np.array([(q[0][r["id"]]["correct"] + q[1][r["id"]]["correct"]) / 2 for r in U])
    gen = np.array([r["generator_model"] for r in U])
    src = np.array([r["source_id"] for r in U])
    st = np.array([f'{r["perturbation_class"]}|{r["intensity"]}' for r in U])
    X = stats._design(gen, src, st)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    fitted = X @ beta
    gcols = X[:, :3] @ beta[:3]
    return y, gen, src, st, {"null": np.clip(fitted - gcols, 0.005, 0.995),
                             "observed": np.clip(fitted, 0.005, 0.995)}


Y, GEN, SRC, ST, PS = setup()


def one(args):
    scen, k = args
    p = PS[scen]
    rng = np.random.default_rng([STREAM, 0 if scen == "null" else 1, k])
    ys = (rng.random((2, len(p))) < p).mean(0)
    c = stats.generator_contrast(ys, GEN, SRC, ST, n_resamples=B, seed=int(rng.integers(2**31)))
    return scen, k, {key: (v["gap"], v["sim_lo"], v["sim_hi"], v["lo"], v["hi"]) for key, v in c["pairs"].items()}, \
        stats.decision(c, MARGIN)


def main():
    path = os.path.join(RUN, "coverage.json")
    if os.path.exists(path):
        sys.exit(f"exists: {path}")
    prog = os.path.join(RUN, "coverage-progress.jsonl")
    truth = {s: stats.pair_diffs(stats.generator_effects(p, GEN, SRC, ST)) for s, p in PS.items()}
    jobs = [(s, k) for s in ("null", "observed") for k in range(SIMS)]
    res = {s: [] for s in PS}
    t0 = time.time()
    with Pool(WORKERS) as pool:
        for n, (s, k, pairs, dec) in enumerate(pool.imap_unordered(one, jobs, chunksize=4), 1):
            res[s].append((k, pairs, dec))
            if n % 50 == 0 or n == len(jobs):
                append_progress(prog, {"done": n, "of": len(jobs), "seconds": round(time.time() - t0, 1)})
    out = {"sims_per_scenario": SIMS, "resamples_per_sim": B, "simulation_stream": STREAM, "workers": WORKERS,
           "outcome": "OLMo-2-7B-DPO pooled runs, first judge, 956 unanswerable cohort rows", "margin": MARGIN,
           "seconds": round(time.time() - t0, 1), "scenarios": {}}
    for s, lst in res.items():
        tr = truth[s]
        keys = list(tr)
        allc = [all(pr[key][1] <= tr[key] <= pr[key][2] for key in keys) for _, pr, _ in lst]
        per = {key: float(np.mean([pr[key][1] <= tr[key] <= pr[key][2] for _, pr, _ in lst])) for key in keys}
        marg = {key: float(np.mean([pr[key][3] <= tr[key] <= pr[key][4] for _, pr, _ in lst])) for key in keys}
        decs = [d for _, _, d in lst]
        cov = float(np.mean(allc))
        out["scenarios"][s] = {
            "true_gaps": tr, "n": len(lst),
            "simultaneous_coverage_all_six": cov,
            "simultaneous_coverage_mc_se": float(np.sqrt(cov * (1 - cov) / len(lst))),
            "per_pair_simultaneous_coverage": per, "per_pair_marginal_percentile_coverage": marg,
            "decision_shares": {d: decs.count(d) / len(decs) for d in sorted(set(decs))}}
    with open_new(path) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({s: {k: v for k, v in r.items() if k in ("simultaneous_coverage_all_six", "decision_shares")}
                      for s, r in out["scenarios"].items()}, indent=1))


if __name__ == "__main__":
    main()
