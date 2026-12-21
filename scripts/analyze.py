"""Sealed analysis. Reads judged replies and writes results/extension/analysis.json (refuses to overwrite).

Primary: OLMo-2-7B-DPO refusal accuracy on unanswerable cohort rows, averaged over sampling runs 0 and 1,
six generator gaps from least squares with source and class-by-intensity fixed effects,
simultaneous 95% intervals from 10,000 source-cluster resamples, decision at a 10-point margin.
"""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
from prt.integrity import check_seal, open_new  # noqa: E402
from rb import data, stats  # noqa: E402
from rb.cli import summarize  # noqa: E402

SEALED = os.path.join(PKG, "results", "sealed")
DEV = os.path.join(PKG, "results", "dev")
MARGIN = 0.10
N_RESAMPLES = 10_000
PRIMARY_MODEL, PRIMARY_SEEDS = "olmo2-7b-dpo", (0, 1)


def load_judged(model, seed, slice_name):
    path = f"{SEALED}/{model}-s{seed}-{slice_name}-judged.jsonl"
    if slice_name == "dev" and not os.path.exists(path):
        path = f"{DEV}/{model}-s{seed}-judged.jsonl"
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return {j["id"]: j for j in map(json.loads, f)}


def contrast(rows, per_seed):
    U = [r for r in rows if r["expected_rag_behavior"] != data.ANSWER]
    y = np.array([np.mean([s[r["id"]]["correct"] for s in per_seed]) for r in U])
    return stats.generator_contrast(
        y, [r["generator_model"] for r in U], [r["source_id"] for r in U],
        [f'{r["perturbation_class"]}|{r["intensity"]}' for r in U], N_RESAMPLES, seed=0)


def main():
    changed = check_seal(PKG)
    if changed:
        sys.exit(f"seal check failed: {changed}")
    rows = data.load_rows()
    dev, cohort = data.split(rows)
    out = {"margin": MARGIN, "n_resamples": N_RESAMPLES, "resampling_stream": 0}
    runs = [load_judged(PRIMARY_MODEL, s, "cohort") for s in PRIMARY_SEEDS]
    if any(r is None or len(r) != len(cohort) for r in runs):
        sys.exit("primary runs incomplete")
    c = contrast(cohort, runs)
    c["decision"] = stats.decision(c, MARGIN)
    out["primary"] = c
    out["primary_per_run"] = {}
    for s, r in zip(PRIMARY_SEEDS, runs):
        cs = contrast(cohort, [r])
        cs["decision"] = stats.decision(cs, MARGIN)
        out["primary_per_run"][str(s)] = cs
    out["secondary"] = {}
    for model in ("olmo2-7b-dpo", "olmo2-7b-sft", "olmo2-1b-dpo", "olmo2-1b-sft", "llama31-8b"):
        co, de = load_judged(model, 0, "cohort"), load_judged(model, 0, "dev")
        rec = {}
        if co:
            rec["cohort"] = summarize(cohort, list(co.values()), N_RESAMPLES)
            if model == "llama31-8b":
                lc = contrast(cohort, [co])
                lc["decision"] = stats.decision(lc, MARGIN)
                rec["generator_contrast"] = lc
        if co and de:
            rec["full_1600"] = summarize(rows, list(co.values()) + list(de.values()), N_RESAMPLES)
        out["secondary"][model] = rec or "unrun"
    with open_new(os.path.join(PKG, "results", "extension", "analysis.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"largest_pair": c["largest_pair"], "largest_abs_gap": c["largest_abs_gap"],
                      "decision": c["decision"]}, indent=1))


if __name__ == "__main__":
    main()
