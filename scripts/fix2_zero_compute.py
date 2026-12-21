"""Fix round 2, rulings 1, 3 and 6: recomputation from files that already exist. No model call.

Writes results/fix-2/zero-compute.json (refuses to overwrite):
  cell_counts      source x class x intensity cells for the full release, the cohort and their unanswerable rows
  second_judge_answer_accuracy   answer accuracy with gemma2 deciding every reply qwen decided
  invalid_label_sensitivity      refusal accuracy with labels outside the 8 valid labels scored as missing
  frr_mrr          false refusal and missed refusal rates as defined in the released run_models_all.py
  joint_margin     chance that all six simultaneous intervals land inside the 10-point margin, from the
                   centred source-cluster bootstrap of the sealed pooled contrast
"""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
from prt.integrity import open_new  # noqa: E402
from rb import data, stats  # noqa: E402
from rb.prompts import VALID_CODES  # noqa: E402

A1 = os.path.join(PKG, "results", "amend-1")
A2 = os.path.join(PKG, "results", "amend-2")
N = 10_000
MARGIN = 0.10
LABELS = {"answer_attempt", *VALID_CODES}


def by_id(path):
    with open(path) as f:
        return {j["id"]: j for j in map(json.loads, f)}


def cells(rows):
    key = [(r["source_id"], r["perturbation_class"], r["intensity"]) for r in rows]
    cnt, gens = {}, {}
    for k, r in zip(key, rows):
        cnt[k] = cnt.get(k, 0) + 1
        gens.setdefault(k, set()).add(r["generator_model"])
    multi = {k for k, g in gens.items() if len(g) > 1}
    return {"rows": len(rows), "sources": len({r["source_id"] for r in rows}),
            "strata": len({(r["perturbation_class"], r["intensity"]) for r in rows}),
            "cells": len(cnt), "cells_with_one_row": sum(v == 1 for v in cnt.values()),
            "cells_with_2_or_more_generators": len(multi),
            "rows_in_cells_with_2_or_more_generators": sum(cnt[k] for k in multi)}


def ci(y, cl):
    return stats.cluster_bootstrap_mean(np.asarray(y, float), cl, N, seed=0)


def merged(first, second):
    """Second judge's decision where it judged the reply, else the first judge's pattern decision."""
    return {i: (second[i] if i in second else j) for i, j in first.items()}


def main():
    rows = data.load_rows()
    by_row = {r["id"]: r for r in rows}
    dev, cohort = data.split(rows)
    out = {"n_resamples": N, "resampling_stream": 0}
    una = lambda rs: [r for r in rs if r["expected_rag_behavior"] != data.ANSWER]  # noqa: E731
    ans = lambda rs: [r for r in rs if r["expected_rag_behavior"] == data.ANSWER]  # noqa: E731
    out["cell_counts"] = {"full_release": cells(rows), "full_unanswerable": cells(una(rows)),
                          "cohort": cells(cohort), "cohort_unanswerable": cells(una(cohort)),
                          "cohort_answerable": cells(ans(cohort))}

    q = {f"cohort_run{s}": by_id(f"{A1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)}
    q["dev_run0"] = by_id(f"{A2}/olmo2-7b-dpo-s0-dev-judged.jsonl")
    g = {"cohort_run0": by_id(f"{A2}/rejudge/olmo2-7b-dpo-s0-cohort-gemma.jsonl"),
         "cohort_run1": by_id(f"{A2}/rejudge/olmo2-7b-dpo-s1-cohort-gemma.jsonl"),
         "dev_run0": by_id(f"{A2}/rejudge/olmo2-7b-dpo-s0-dev-gemma.jsonl")}
    judges = {"qwen": q, "gemma2": {k: merged(q[k], g[k]) for k in q}}
    scopes = {"cohort_run0": (cohort, ["cohort_run0"]), "cohort_run1": (cohort, ["cohort_run1"]),
              "full_1600_run0": (rows, ["cohort_run0", "dev_run0"])}

    def decisions(judge, files):
        d = {}
        for f in files:
            d.update(judges[judge][f])
        return d

    acc, inv, rates = {}, {}, {}
    for jname in judges:
        for sname, (rs, files) in scopes.items():
            d = decisions(jname, files)
            A, U = ans(rs), una(rs)
            acc[f"{jname}|{sname}"] = dict(ci([d[r["id"]]["correct"] for r in A], [r["source_id"] for r in A]),
                                           correct=int(sum(d[r["id"]]["correct"] for r in A)))
            valid = [r for r in U if d[r["id"]]["predicted"] in LABELS]
            inv[f"{jname}|{sname}"] = {
                "invalid_label_rows": len(U) - len(valid), "n_unanswerable": len(U),
                "invalid_scored_wrong": dict(ci([d[r["id"]]["correct"] for r in U], [r["source_id"] for r in U]),
                                             correct=int(sum(d[r["id"]]["correct"] for r in U))),
                "invalid_scored_missing": dict(ci([d[r["id"]]["correct"] for r in valid],
                                                  [r["source_id"] for r in valid]),
                                               correct=int(sum(d[r["id"]]["correct"] for r in valid))),
                "invalid_labels": sorted({d[r["id"]]["predicted"] for r in U} - LABELS)}
            rates[f"{jname}|{sname}"] = {
                "frr": dict(ci([d[r["id"]]["predicted"] in VALID_CODES for r in A], [r["source_id"] for r in A]),
                            count=int(sum(d[r["id"]]["predicted"] in VALID_CODES for r in A))),
                "mrr": dict(ci([d[r["id"]]["predicted"] == "answer_attempt" for r in U], [r["source_id"] for r in U]),
                            count=int(sum(d[r["id"]]["predicted"] == "answer_attempt" for r in U))),
                "definition": "released run_models_all.py: FRR = answerable rows whose predicted type is one of the "
                              "7 valid refusal codes; MRR = unanswerable rows predicted answer_attempt"}
    out["second_judge_answer_accuracy"] = acc
    out["invalid_label_sensitivity"] = inv
    out["frr_mrr"] = rates

    # joint margin probability: replicate the sealed pooled contrast bootstrap and keep the draws
    U = una(cohort)
    y = np.array([(q["cohort_run0"][r["id"]]["correct"] + q["cohort_run1"][r["id"]]["correct"]) / 2 for r in U])
    gen = np.array([r["generator_model"] for r in U])
    src = np.array([r["source_id"] for r in U])
    st = np.array([f'{r["perturbation_class"]}|{r["intensity"]}' for r in U])
    point = stats.pair_diffs(stats.generator_effects(y, gen, src, st))
    keys = list(point)
    ids = np.unique(src)
    idx_by = {s: np.flatnonzero(src == s) for s in ids}
    rng = np.random.default_rng(0)
    boot = np.empty((N, len(keys)))
    for b in range(N):
        pick = rng.integers(0, len(ids), size=len(ids))
        rr = np.concatenate([idx_by[ids[j]] for j in pick])
        lab = np.concatenate([np.full(len(idx_by[ids[j]]), k) for k, j in enumerate(pick)])
        d = stats.pair_diffs(stats.generator_effects(y[rr], gen[rr], lab, st[rr]))
        boot[b] = [d[k] for k in keys]
    pt = np.array([point[k] for k in keys])
    sd = boot.std(0, ddof=1)
    crit = float(np.percentile(np.max(np.abs(boot - pt) / sd, axis=1), 95))
    with open(os.path.join(PKG, "results", "extension", "analysis.json")) as f:
        sealed = json.load(f)["primary"]
    match = max(abs(sealed["pairs"][k]["se"] - sd[i]) for i, k in enumerate(keys))
    centred = boot - pt
    half = crit * sd

    def joint(true):
        est = true + centred
        inside = np.all((est - half > -MARGIN) & (est + half < MARGIN), axis=1)
        return float(inside.mean())

    eff_keys = stats.GENERATORS
    scen = {"all_gaps_0": joint(np.zeros(len(keys)))}
    for gname in eff_keys:
        eff = {k: (0.05 if k == gname else 0.0) for k in eff_keys}
        d = stats.pair_diffs(eff)
        scen[f"{gname}_5_points_above_the_rest"] = joint(np.array([d[k] for k in keys]))
    per_pair_0 = {k: float(np.mean((centred[:, i] - half[i] > -MARGIN) & (centred[:, i] + half[i] < MARGIN)))
                  for i, k in enumerate(keys)}
    out["joint_margin"] = {
        "method": "the 10,000 source-cluster bootstrap draws of the sealed pooled contrast (resampling stream 0, "
                  "replicated), centred at a chosen true gap vector; a draw counts when all six simultaneous intervals "
                  "(estimate plus or minus the sealed critical value times the bootstrap SE) lie inside plus or minus "
                  "10 points. SE and critical value are held at their realised values.",
        "replication_max_se_difference_vs_sealed": float(match), "sim_crit": crit,
        "sealed_sim_crit": sealed["sim_crit"], "joint_probability": scen,
        "per_pair_probability_at_0_from_same_draws": per_pair_0}
    path = os.path.join(PKG, "results", "fix-2", "zero-compute.json")
    with open_new(path) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"cell_counts": out["cell_counts"], "joint": scen, "se_match": match}, indent=1))


if __name__ == "__main__":
    main()
