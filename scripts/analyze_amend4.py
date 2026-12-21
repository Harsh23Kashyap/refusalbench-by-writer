"""AMENDMENT-4: exact-code refusal accuracy split into refusal rate times code accuracy given a refusal.

For every checkpoint, run and judge on the 956 unanswerable cohort rows:
  refused   predicted type is one of the 7 released refusal codes
  A         exact-code refusal accuracy, mean of correct
  R         refusal rate, mean of refused; matched constant: always refuse (R = 1)
  C         code accuracy given a refusal, sum(correct) / sum(refused)
  K_best    best constant code on the same refused rows: max over the 7 codes of the share of refused rows
            whose gold label is that code, re-chosen inside every resample
  K_info    always REFUSE_INFO_MISSING_IN_CONTEXT on the same refused rows (fixed code)
A = R * C holds exactly. Intervals: 95% percentile, 10,000 source-cluster resamples, resampling stream 0.
Writes results/amend-4/decomposition.json and refuses to overwrite it.
AMEND4_RUN and AMEND4_N override the run directory and resample count for smoke tests only.
"""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
from prt.integrity import check_seal, open_new  # noqa: E402
from rb import data  # noqa: E402
from rb.prompts import VALID_CODES  # noqa: E402

R1, R2, R3 = (os.path.join(PKG, "results", f"amend-{i}") for i in (1, 2, 3))
RUN = os.environ.get("AMEND4_RUN", os.path.join(PKG, "results", "amend-4"))
N = int(os.environ.get("AMEND4_N", "10000"))
INFO = "REFUSE_INFO_MISSING_IN_CONTEXT"
CODES = list(VALID_CODES)
SEALS = ["results/freeze.json"] + [f"results/amend-{i}/freeze.json" for i in (1, 2, 3, 4)]


def by_id(path):
    with open(path) as f:
        return {j["id"]: j for j in map(json.loads, f)}


def merged(first, second):
    return {i: (second[i] if i in second else j) for i, j in first.items()}


def judged_sets():
    """(name, primary flag, list of decision dicts); a pooled entry lists both runs."""
    oq = [by_id(f"{R1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)]
    og = [merged(oq[s], by_id(f"{R2}/rejudge/olmo2-7b-dpo-s{s}-cohort-gemma.jsonl")) for s in (0, 1)]
    lq = by_id(f"{R3}/llama31-8b-s0-cohortU-judged.jsonl")
    lg = merged(lq, by_id(f"{R3}/rejudge/llama31-8b-s0-cohortU-gemma.jsonl"))
    return [("olmo2_7b_dpo_run0|qwen", True, [oq[0]]), ("llama31_8b_run0|qwen", True, [lq]),
            ("olmo2_7b_dpo_run1|qwen", False, [oq[1]]), ("olmo2_7b_dpo_pooled_runs|qwen", False, oq),
            ("olmo2_7b_dpo_run0|gemma2", False, [og[0]]), ("olmo2_7b_dpo_run1|gemma2", False, [og[1]]),
            ("olmo2_7b_dpo_pooled_runs|gemma2", False, og), ("llama31_8b_run0|gemma2", False, [lg])]


def per_source(U, decs):
    """Per-source sums: rows, correct, refused, and refused rows by gold code (columns follow CODES)."""
    srcs = sorted({r["source_id"] for r in U})
    ix = {s: k for k, s in enumerate(srcs)}
    rows = np.zeros(len(srcs)); cor = np.zeros(len(srcs)); ref = np.zeros(len(srcs))
    by_gold = np.zeros((len(srcs), len(CODES)))
    bad = 0
    for d in decs:
        for r in U:
            j, k = d[r["id"]], ix[r["source_id"]]
            refused = j["predicted"] in VALID_CODES
            bad += int(j["correct"] and not refused)
            rows[k] += 1; cor[k] += j["correct"]; ref[k] += refused
            if refused:
                by_gold[k, CODES.index(r["expected_rag_behavior"])] += 1
    return rows, cor, ref, by_gold, bad


def stats_from(rows, cor, ref, by_gold):
    A, R = cor.sum(-1) / rows.sum(-1), ref.sum(-1) / rows.sum(-1)
    C = cor.sum(-1) / ref.sum(-1)
    shares = by_gold.sum(-2) / ref.sum(-1)[..., None]
    return A, R, C, shares


def interval(boot):
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(lo), float(hi)


def row_se(U, decs, seed=0):
    """Row bootstrap SE of C (every row its own unit), for the cluster-unit comparison."""
    cor = np.array([d[r["id"]]["correct"] for d in decs for r in U], float)
    ref = np.array([d[r["id"]]["predicted"] in VALID_CODES for d in decs for r in U], float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(cor), size=(N, len(cor)))
    return float((cor[draws].sum(1) / ref[draws].sum(1)).std(ddof=1))


def analyse(U, decs):
    rows, cor, ref, by_gold, bad = per_source(U, decs)
    A, R, C, shares = stats_from(rows, cor, ref, by_gold)
    best = CODES[int(np.argmax(shares))]
    rng = np.random.default_rng(0)
    draws = rng.integers(0, len(rows), size=(N, len(rows)))
    bA, bR, bC, bS = stats_from(rows[draws], cor[draws], ref[draws], by_gold[draws])
    bK = bS.max(1)
    bI = bS[:, CODES.index(INFO)]
    d_best = bC - bK
    lo, hi = interval(d_best)
    verdict = ("codes beat the best constant on the refused rows" if lo > 0
               else "codes below the best constant on the refused rows" if hi < 0 else "not separable")
    cl_se = float(bC.std(ddof=1))
    rs = row_se(U, decs)
    return {
        "rows": int(rows.sum()), "sources": int(len(rows)), "correct": int(cor.sum()), "refused": int(ref.sum()),
        "correct_without_refusal": int(bad),
        "A_exact_code_accuracy": {"mean": float(A), "lo": interval(bA)[0], "hi": interval(bA)[1]},
        "R_refusal_rate": {"mean": float(R), "lo": interval(bR)[0], "hi": interval(bR)[1],
                           "always_refuse": 1.0, "minus_always_refuse": float(R - 1.0)},
        "C_code_accuracy_given_refusal": {"mean": float(C), "lo": interval(bC)[0], "hi": interval(bC)[1],
                                          "cluster_se": cl_se, "row_se": rs, "cluster_over_row_se": cl_se / rs},
        "identity_A_minus_R_times_C": float(A - R * C),
        "refused_gold_shares": {c: float(s) for c, s in zip(CODES, shares)},
        "K_best_constant_on_refused": {"code_at_point": best, "share": float(shares.max()),
                                       "lo": interval(bK)[0], "hi": interval(bK)[1],
                                       "draws_where_code_differs": float(np.mean(np.argmax(bS, 1)
                                                                                 != CODES.index(best)))},
        "C_minus_K_best": {"mean": float(C - shares.max()), "lo": lo, "hi": hi, "verdict": verdict},
        "C_minus_K_info": {"mean": float(C - shares[CODES.index(INFO)]),
                           "lo": interval(bC - bI)[0], "hi": interval(bC - bI)[1],
                           "K_info_share": float(shares[CODES.index(INFO)])},
        "A_minus_R_times_K_best": {"mean": float(A - R * shares.max()),
                                   "lo": interval(bA - bR * bK)[0], "hi": interval(bA - bR * bK)[1],
                                   "meaning": "model against a policy that refuses on the same rows and always "
                                              "names the best constant code there"},
    }


def main():
    changed = [c for s in SEALS if "AMEND4_RUN" not in os.environ or "amend-4" not in s
               for c in check_seal(PKG, s)]
    if changed:
        sys.exit(f"seal check failed: {changed}")
    rows = data.load_rows()
    _, cohort = data.split(rows)
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    if len(U) != 956:
        sys.exit(f"expected 956 unanswerable cohort rows, got {len(U)}")
    out = {"n_resamples": N, "resampling_stream": 0, "n_unanswerable": len(U), "codes": CODES,
           "primary": ["olmo2_7b_dpo_run0|qwen", "llama31_8b_run0|qwen"], "results": {}}
    for name, primary, decs in judged_sets():
        if any(set(d) < {r["id"] for r in U} for d in decs):
            sys.exit(f"{name}: judged ids do not cover the 956 rows")
        rec = analyse(U, decs)
        rec["primary"] = primary
        out["results"][name] = rec
    with open_new(os.path.join(RUN, "decomposition.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: {"A": v["A_exact_code_accuracy"]["mean"], "R": v["R_refusal_rate"]["mean"],
                          "C": v["C_code_accuracy_given_refusal"]["mean"], "D": v["C_minus_K_best"]}
                      for k, v in out["results"].items()}, indent=1))


if __name__ == "__main__":
    main()
