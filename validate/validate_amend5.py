"""Second implementation for AMENDMENT-5 (results/amend-5/coverage.json): the coverage check of the sealed
simultaneous intervals for the pooled OLMo-2-7B-DPO contrast.

Written from AMENDMENT-5.md, AMENDMENT-4.md item 3 and PROTOCOL.md (fixed-effects contrast, simultaneous intervals,
10-point margin, decision rule). Imports nothing from src/ or scripts/; parsing and scoring come from the earlier
validators validate/validate_fix2.py and validate/validate_amend3.py.

coverage.json keeps summaries only, not the per-data-set intervals, so this file checks three things:
1. The outcome and the model: the pooled first-judge outcome rebuilt from the raw files gives the sealed point gaps
   exactly; the additive model refitted here gives the reported true gaps of the observed scenario (1e-6) and null
   true gaps near 0 (0.005; the null construction depends on how the generator effects are zeroed).
2. Internal arithmetic of the summary: sizes, stream, fit count, Monte Carlo SE, coverage values on the 1/n grid,
   all-six coverage at most every per-pair coverage, decision labels from the sealed rule and shares summing to 1.
3. A smaller replication on its own simulation stream (100 data sets per scenario, 400 source-cluster resamples,
   4 worker processes, one SeedSequence child per data set):
   all-six coverage and the null share called "generator dependence" must agree with the report within 3 combined
   Monte Carlo SEs. This is a statistical check, so a chance failure is possible at about the 0.3% level.
Planted corruptions of the summary must each be rejected.

Usage (from the package folder, through prt heavy because it simulates):
  environment/.venv/bin/python validate/validate_amend5.py --out <new file>
"""
import argparse
import copy
import json
import os
import sys
from multiprocessing import Pool

os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_fix2 import ANSWER, GENS, MARGIN, PNAMES, Checks, close, onehot, read_jsonl, sha, DATA  # noqa: E402
from validate_amend3 import FALLBACKS, OLMO, gaps, score  # noqa: E402

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(PKG, "results", "amend-5")
STREAM, NS, BR, WORKERS = 20261218, 100, 400, 4
LABELS = {"generator dependence", "no dependence beyond margin", "inconclusive"}


def decide(lo, hi):
    if np.any(lo > 0) or np.any(hi < 0):
        return "generator dependence"
    if np.all(lo >= -MARGIN) and np.all(hi <= MARGIN):
        return "no dependence beyond margin"
    return "inconclusive"


def sim_intervals(y, gen, src, strat, rng):
    pt = gaps(y, gen, [src, strat])
    sources = sorted(set(src))
    rows_of = [np.flatnonzero(src == s) for s in sources]
    boot = np.empty((BR, len(PNAMES)))
    for b in range(BR):
        draw = rng.integers(0, len(sources), len(sources))
        idx = np.concatenate([rows_of[k] for k in draw])
        rel = np.concatenate([np.full(len(rows_of[k]), t) for t, k in enumerate(draw)])
        boot[b] = gaps(y[idx], gen[idx], [rel, strat[idx]])
    se = boot.std(axis=0, ddof=1)
    crit = np.quantile(np.max(np.abs(boot - pt) / se, axis=1), 0.95)
    return pt - crit * se, pt + crit * se


def build(d):
    """Outcome, design and the two probability vectors of the simulation, from the raw files."""
    by_id = {r["id"]: r for r in d["dataset"]}
    U = [i for i in d["cohort_ids"] if by_id[i]["expected_rag_behavior"] != ANSWER]
    chk = Checks()
    O = [score(chk, f"olmo run {s}", d[f"o{s}_r"], d[f"o{s}_j"], d[f"o{s}_s"], d["cohort_ids"], by_id)[0]["qwen"]
         for s in (0, 1)]
    y = np.array([(O[0][i][1] + O[1][i][1]) / 2 for i in U])
    gen = np.array([by_id[i]["generator_model"] for i in U])
    src = np.array([by_id[i]["source_id"] for i in U])
    strat = np.array([by_id[i]["perturbation_class"] + "|" + by_id[i]["intensity"] for i in U])
    G = np.zeros((len(U), len(GENS)))
    G[np.arange(len(U)), [GENS.index(g) for g in gen]] = 1
    X = np.hstack([G, onehot(list(src)), onehot(list(strat))])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    fit = X @ beta
    p = {"observed": np.clip(fit, 0.005, 0.995), "null": np.clip(fit - G @ beta[:len(GENS)], 0.005, 0.995)}
    return chk, y, gen, src, strat, p


def _one(args):
    seed, gen, src, strat, ps, tr = args
    rng = np.random.default_rng(seed)
    ysim = (rng.random(len(ps)) < ps).astype(float) / 2 + (rng.random(len(ps)) < ps).astype(float) / 2
    lo, hi = sim_intervals(ysim, gen, src, strat, rng)
    return bool(np.all((lo <= tr) & (tr <= hi))), decide(lo, hi)


def replicate(gen, src, strat, p, truth):
    seeds = np.random.SeedSequence(STREAM).spawn(2 * NS)
    out = {}
    with Pool(WORKERS) as pool:
        for j, (s, ps) in enumerate(p.items()):
            res = pool.map(_one, [(seeds[j * NS + k], gen, src, strat, ps, truth[s]) for k in range(NS)])
            allc, decs = [r[0] for r in res], [r[1] for r in res]
            cov = float(np.mean(allc))
            out[s] = {"n": NS, "resamples": BR, "simultaneous_coverage_all_six": cov,
                      "mc_se": float(np.sqrt(max(cov * (1 - cov), 1e-4) / NS)),
                      "generator_dependence_share": decs.count("generator dependence") / NS}
    return out


def check(d, chk, cache):
    rep, sealed = d["coverage"], d["sealed"]["primary"]
    y, gen, src, strat, p = cache["y"], cache["gen"], cache["src"], cache["strat"], cache["p"]
    own = gaps(y, gen, [src, strat])
    chk.add("pooled first-judge outcome gives the sealed point gaps exactly (956 rows, 90 sources)",
            len(y) == sealed["n_rows"] == 956 and all(close(own[k], sealed["pairs"][n]["gap"]) for k, n in enumerate(PNAMES)))
    truth = {s: gaps(ps, gen, [src, strat]) for s, ps in p.items()}
    sc = rep.get("scenarios", {})
    chk.add("two scenarios, null and observed", sorted(sc) == ["null", "observed"], sorted(sc))
    if sorted(sc) != ["null", "observed"]:
        return
    chk.add("observed true gaps equal the refitted additive model's gaps (1e-6)",
            all(abs(truth["observed"][k] - sc["observed"]["true_gaps"][n]) <= 1e-6 for k, n in enumerate(PNAMES)),
            [round(sc["observed"]["true_gaps"][n], 5) for n in PNAMES])
    chk.add("null true gaps within 0.005 of 0 and of this refit",
            all(abs(sc["null"]["true_gaps"][n]) <= 0.005 and abs(truth["null"][k] - sc["null"]["true_gaps"][n]) <= 0.005
                for k, n in enumerate(PNAMES)), [round(sc["null"]["true_gaps"][n], 5) for n in PNAMES])
    n, b = rep["sims_per_scenario"], rep["resamples_per_sim"]
    chk.add("sizes and stream as sealed: 400 data sets per scenario, 1,000 resamples, stream 20261214, margin 0.10",
            n == 400 and b == 1000 and rep["simulation_stream"] == 20261214 and close(rep["margin"], MARGIN) and
            all(sc[s]["n"] == n for s in sc))
    chk.add("fit count is 2 x 400 x 1,001", rep["fits"] == 2 * n * (b + 1), rep["fits"])
    for s, r in sc.items():
        cov = r["simultaneous_coverage_all_six"]
        per = r["per_pair_simultaneous_coverage"]
        grid = [cov] + list(per.values()) + list(r["per_pair_marginal_percentile_coverage"].values()) + \
            [v for v in r["decision_shares"].values()]
        chk.add(f"{s}: every coverage and share lies on the 1/{n} grid", all(abs(v * n - round(v * n)) <= 1e-9 for v in grid))
        chk.add(f"{s}: Monte Carlo SE equals sqrt(c(1-c)/n)", close(r["simultaneous_coverage_mc_se"], np.sqrt(cov * (1 - cov) / n)))
        chk.add(f"{s}: all-six coverage at most every per-pair coverage", sorted(per) == sorted(PNAMES) and
                all(cov <= v + 1e-12 for v in per.values()))
        chk.add(f"{s}: decision labels from the sealed rule, shares sum to 1",
                set(r["decision_shares"]) <= LABELS and close(sum(r["decision_shares"].values()), 1.0),
                r["decision_shares"])
        m = cache["rep"][s]
        tol = 3 * np.sqrt(m["mc_se"] ** 2 + max(r["simultaneous_coverage_mc_se"], 0.005) ** 2)
        chk.add(f"{s}: all-six coverage agrees with this file's replication within 3 combined MC SEs",
                abs(m["simultaneous_coverage_all_six"] - cov) <= tol,
                f"{m['simultaneous_coverage_all_six']:.3f} ({NS} sets, {BR} resamples) vs {cov:.4f}, tol {tol:.3f}")
        if s == "null":
            gd = r["decision_shares"].get("generator dependence", 0.0)
            se2 = np.sqrt(max(gd * (1 - gd), 1e-4) / n + max(m["generator_dependence_share"] * (1 - m["generator_dependence_share"]), 1e-4) / NS)
            chk.add("null: share called generator dependence agrees with the replication within 3 combined MC SEs",
                    abs(m["generator_dependence_share"] - gd) <= 3 * se2,
                    f"{m['generator_dependence_share']:.3f} vs {gd:.4f}")


def corruptions(d):
    def c(fn):
        e = copy.deepcopy(d)
        fn(e)
        return e

    def reorder(e):
        sc = e["coverage"]["scenarios"]
        sc["null"], sc["observed"] = sc["observed"], sc["null"]

    def score_change(e):
        e["coverage"]["scenarios"]["observed"]["simultaneous_coverage_all_six"] += 1 / 400

    def membership(e):
        ds = e["coverage"]["scenarios"]["null"]["decision_shares"]
        ds.pop(max(ds, key=ds.get))

    def label_flip(e):
        ds = e["coverage"]["scenarios"]["null"]["decision_shares"]
        k = max(ds, key=ds.get)
        ds["no dependence"] = ds.pop(k)

    def true_gap(e):
        e["coverage"]["scenarios"]["observed"]["true_gaps"]["claude-gpt"] += 0.01

    def fits(e):
        e["coverage"]["fits"] -= 1

    return {"reorder: null and observed scenario blocks swapped": c(reorder),
            "score change: observed all-six coverage plus one data set": c(score_change),
            "membership change: largest null decision share dropped": c(membership),
            "label flip: a null decision label renamed outside the sealed rule": c(label_flip),
            "observed true gap plus 1 point": c(true_gap), "fit count minus 1": c(fits)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    d = {"dataset": read_jsonl(DATA),
         "cohort_ids": [x.strip() for x in open(os.path.join(PKG, "results/sealed/cohort-ids.txt")) if x.strip()],
         "coverage": json.load(open(os.path.join(RUN, "coverage.json"))),
         "sealed": json.load(open(os.path.join(PKG, "results/extension/analysis.json")))}
    for s, f in OLMO.items():
        for k, p in f.items():
            d[f"o{s}_{k}"] = read_jsonl(os.path.join(PKG, p))
    chk, y, gen, src, strat, p = build(d)
    truth = {s: gaps(ps, gen, [src, strat]) for s, ps in p.items()}
    cache = {"y": y, "gen": gen, "src": src, "strat": strat, "p": p, "rep": replicate(gen, src, strat, p, truth)}
    check(d, chk, cache)
    seal = json.load(open(os.path.join(RUN, "freeze.json")))
    chk.add("AMENDMENT-5 seal: every sealed file still has its sealed sha256",
            all(sha(os.path.join(PKG, f)) == h for f, h in seal["files"].items()), seal.get("sealed_at"))
    er = json.load(open(os.path.join(RUN, "extension-run.json")))
    chk.add("AMENDMENT-5 run record: exit code 0 and every listed output exists",
            er.get("exit_code") == 0 and all(os.path.exists(os.path.join(PKG, o)) for o in er.get("outputs", [])))
    tests = []
    for name, e in corruptions(d).items():
        ck = Checks()
        try:
            check(e, ck, cache)
            failed = ck.failed()
        except Exception as ex:
            failed = [f"exception: {type(ex).__name__}: {ex}"]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:6]})
    rec = {"label": "second implementation, AMENDMENT-5 coverage summary", "validator": "validate/validate_amend5.py",
           "inputs": {os.path.relpath(os.path.join(RUN, "coverage.json"), PKG): sha(os.path.join(RUN, "coverage.json"))} |
           {p_: sha(os.path.join(PKG, p_)) for f in OLMO.values() for p_ in f.values()},
           "replication": {"simulation_stream": STREAM, **cache["rep"]}, "lstsq_fallbacks_parent_process": FALLBACKS[0],
           "n_checks": len(chk.items), "n_failed": len(chk.failed()), "failed": chk.failed(), "checks": chk.items,
           "corruption_tests": tests,
           "not_covered": "per-data-set intervals (not stored by the producer); the 400 x 1,000 run itself, of which "
                          "only a 100 x 400 replication on another stream is redone here",
           "passed": not chk.failed() and all(t["rejected"] for t in tests)}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("n_failed", "failed", "replication", "passed")} |
                     {"corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests)}, indent=1))


if __name__ == "__main__":
    main()
