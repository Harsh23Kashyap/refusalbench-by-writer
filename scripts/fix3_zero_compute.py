"""Fix round 3, ruling 2: recomputation from files that already exist. No model call.

Writes results/amend-4/zero-compute.json (refuses to overwrite):
  constant_table       accuracy of always naming each of the 7 codes, on all 1,064 unanswerable items and on
                       the 956 unanswerable cohort items, with counts
  paper_range_vs_constants   the paper's 5.1% and 19.3% OLMo-2 DPO endpoints against the best constant and the
                       uniform 1/7 code on the 1,064 items the paper scored (like for like) and on the 956
  population           missed-refusal rate on the 956 cohort rows for every checkpoint, run and judge; the
                       invalid-as-missing scores beside the best constant recomputed on the same reduced rows
"""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
from prt.integrity import open_new  # noqa: E402
from rb import data  # noqa: E402
from rb.prompts import VALID_CODES  # noqa: E402

R1, R2, R3 = (os.path.join(PKG, "results", f"amend-{i}") for i in (1, 2, 3))
RUN = os.environ.get("AMEND4_RUN", os.path.join(PKG, "results", "amend-4"))
LABELS = {"answer_attempt", *VALID_CODES}
PAPER_OLMO_DPO = {"1B": 0.051, "32B": 0.193}  # paper RQ3 text, 'monotonic improvement (5.1% to 19.3%)'


def by_id(path):
    with open(path) as f:
        return {j["id"]: j for j in map(json.loads, f)}


def merged(first, second):
    return {i: (second[i] if i in second else j) for i, j in first.items()}


def table(U):
    gold = [r["expected_rag_behavior"] for r in U]
    t = {c: {"correct": sum(g == c for g in gold), "rate": sum(g == c for g in gold) / len(U)} for c in VALID_CODES}
    best = max(t, key=lambda c: t[c]["rate"])
    return {"n": len(U), "codes": t, "best_code": best, "best_rate": t[best]["rate"],
            "ties_at_best": sorted(c for c in t if t[c]["rate"] == t[best]["rate"])}


def main():
    rows = data.load_rows()
    _, cohort = data.split(rows)
    una = lambda rs: [r for r in rs if r["expected_rag_behavior"] != data.ANSWER]  # noqa: E731
    U_all, U = una(rows), una(cohort)
    out = {"constant_table": {"all_1064": table(U_all), "cohort_956": table(U)}, "uniform_code": 1 / 7}
    pr = {}
    for scope in ("all_1064", "cohort_956"):
        best = out["constant_table"][scope]["best_rate"]
        pr[scope] = {k: {"paper": v, "minus_best_constant_points": round((v - best) * 100, 6),
                         "minus_uniform_points": round((v - 1 / 7) * 100, 6)} for k, v in PAPER_OLMO_DPO.items()}
    out["paper_range_vs_constants"] = pr

    oq = [by_id(f"{R1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)]
    og = [merged(oq[s], by_id(f"{R2}/rejudge/olmo2-7b-dpo-s{s}-cohort-gemma.jsonl")) for s in (0, 1)]
    lq = by_id(f"{R3}/llama31-8b-s0-cohortU-judged.jsonl")
    lg = merged(lq, by_id(f"{R3}/rejudge/llama31-8b-s0-cohortU-gemma.jsonl"))
    sets = {"olmo2_7b_dpo_run0|qwen": oq[0], "olmo2_7b_dpo_run1|qwen": oq[1], "olmo2_7b_dpo_run0|gemma2": og[0],
            "olmo2_7b_dpo_run1|gemma2": og[1], "llama31_8b_run0|qwen": lq, "llama31_8b_run0|gemma2": lg}
    pop = {}
    for name, d in sets.items():
        valid = [r for r in U if d[r["id"]]["predicted"] in LABELS]
        tv = table(valid)
        acc_valid = float(np.mean([d[r["id"]]["correct"] for r in valid]))
        pop[name] = {
            "mrr_cohort_956": {"count": int(sum(d[r["id"]]["predicted"] == "answer_attempt" for r in U)),
                               "n": len(U)},
            "invalid_label_rows": len(U) - len(valid),
            "invalid_scored_missing": {"n": len(valid), "accuracy": acc_valid,
                                       "best_constant_on_same_rows": tv["best_rate"],
                                       "best_constant_code": tv["best_code"],
                                       "minus_best_constant_points": (acc_valid - tv["best_rate"]) * 100}}
        pop[name]["mrr_cohort_956"]["rate"] = pop[name]["mrr_cohort_956"]["count"] / len(U)
    out["population"] = pop
    with open_new(os.path.join(RUN, "zero-compute.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"constant_table": {k: (v["best_code"], v["best_rate"]) for k, v in out["constant_table"].items()},
                      "paper": pr}, indent=1))


if __name__ == "__main__":
    main()
