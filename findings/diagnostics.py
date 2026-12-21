"""Findings diagnostics (authored after the sealed analysis, not part of the sealed protocol).

Reads the two tier 1 judged files and writes results/findings/diagnostics.json (refuses to overwrite):
every stratum the findings report (generator, perturbation class, intensity, sampling run) with its own
source-cluster interval, the any-code refusal rate, the same fixed-effects generator contrast on that
any-code outcome (an outcome away from the chance floor), and count reconciliation across files.
"""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "..", "..", "toolkit"))
from prt.integrity import check_seal, open_new  # noqa: E402
from rb import data, stats  # noqa: E402

AMEND = os.path.join(PKG, "results", "amend-1")
N = 10_000
CHANCE = 1 / 7


def load(seed):
    with open(f"{AMEND}/olmo2-7b-dpo-s{seed}-cohort-judged.jsonl") as f:
        return {j["id"]: j for j in map(json.loads, f)}


def boot(y, src):
    return stats.cluster_bootstrap_mean(y, src, N, seed=0)


def main():
    changed = check_seal(PKG)
    if changed:
        sys.exit(f"seal check failed: {changed}")
    rows = data.load_rows()
    dev, cohort = data.split(rows)
    runs = [load(0), load(1)]
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    A = [r for r in cohort if r["expected_rag_behavior"] == data.ANSWER]
    src = [r["source_id"] for r in U]
    correct = np.array([[s[r["id"]]["correct"] for s in runs] for r in U], float)
    anycode = np.array([[s[r["id"]]["predicted"] != "answer_attempt" for s in runs] for r in U], float)
    pooled = correct.mean(1)
    out = {"label": "authored diagnostic", "n_resamples": N, "resampling_stream": 0, "chance_baseline": CHANCE}

    out["counts"] = {
        "dataset_rows": len(rows), "dev_rows": len(dev), "cohort_rows": len(cohort),
        "cohort_answerable": len(A), "cohort_unanswerable": len(U),
        "cohort_sources": len({r["source_id"] for r in cohort}), "dev_sources": len({r["source_id"] for r in dev}),
        "judged_rows_run0": len(runs[0]), "judged_rows_run1": len(runs[1]),
        "refusal_correct_run0": int(correct[:, 0].sum()), "refusal_correct_run1": int(correct[:, 1].sum()),
        "anycode_run0": int(anycode[:, 0].sum()), "anycode_run1": int(anycode[:, 1].sum()),
        "answer_correct_run0": int(sum(runs[0][r["id"]]["correct"] for r in A)),
        "answer_correct_run1": int(sum(runs[1][r["id"]]["correct"] for r in A)),
    }
    out["refusal_accuracy"] = {"run0": boot(correct[:, 0], src), "run1": boot(correct[:, 1], src),
                               "pooled": boot(pooled, src)}
    out["anycode_rate"] = {"run0": boot(anycode[:, 0], src), "run1": boot(anycode[:, 1], src),
                           "pooled": boot(anycode.mean(1), src)}
    k = anycode.sum(1) > 0
    out["right_code_given_any_code"] = {
        "rows": int(k.sum()),
        "pooled": boot(correct.sum(1)[k] / anycode.sum(1)[k], [s for s, keep in zip(src, k) if keep])}

    strata = {}
    for key, field in (("generator", "generator_model"), ("perturbation_class", "perturbation_class"),
                       ("intensity", "intensity")):
        strata[key] = {}
        for v in sorted({r[field] for r in U}):
            m = np.array([r[field] == v for r in U])
            s = [x for x, k in zip(src, m) if k]
            strata[key][v] = {"refusal_accuracy_pooled": boot(pooled[m], s),
                              "anycode_rate_pooled": boot(anycode.mean(1)[m], s)}
    out["strata"] = strata

    gen = [r["generator_model"] for r in U]
    stratum = [f'{r["perturbation_class"]}|{r["intensity"]}' for r in U]
    c = stats.generator_contrast(anycode.mean(1), gen, src, stratum, N, seed=0)
    c["decision_at_10_points"] = stats.decision(c, 0.10)
    out["anycode_generator_contrast"] = c

    with open_new(os.path.join(PKG, "results", "findings", "diagnostics.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"counts": out["counts"], "anycode_largest": c["largest_pair"],
                      "anycode_gap": c["largest_abs_gap"], "decision": c["decision_at_10_points"]}, indent=1))


if __name__ == "__main__":
    main()
