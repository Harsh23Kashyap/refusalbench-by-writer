"""AMENDMENT-3 analysis of the tier 3 Llama-3.1-8B-Instruct run 0. Usage: analyze_amend3.py primary | after

primary (needs the 956 unanswerable cohort replies judged by qwen and re-judged by gemma2):
  (a) floor check first: pooled exact-code refusal accuracy minus the always-REFUSE_INFO_MISSING_IN_CONTEXT
      baseline (17.8% on these rows), source-cluster interval, with the floor verdict;
  (b) the sealed additive generator contrast and decision rule, and the within-cell check;
  (c) model by generator interaction: the same contrast on Llama run 0 minus OLMo-2-7B-DPO run 0, row by row,
      with simultaneous intervals; every part under both judges.
after (needs the 485 answerable cohort replies too): answer accuracy, FRR and MRR as released, judge agreement.
Each mode writes one new file in the run directory and refuses to overwrite it.
AMEND3_RUN and AMEND3_N override the run directory and resample count for smoke tests only.
"""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, "../../toolkit")
import analyze_amend2 as a2  # noqa: E402
from prt.integrity import check_seal, open_new  # noqa: E402
from rb import data, score, stats  # noqa: E402
from rb.prompts import VALID_CODES  # noqa: E402

A1 = os.path.join(PKG, "results", "amend-1")
A2 = os.path.join(PKG, "results", "amend-2")
RUN = os.environ.get("AMEND3_RUN", os.path.join(PKG, "results", "amend-3"))
N = int(os.environ.get("AMEND3_N", "10000"))
a2.N = N
MARGIN = 0.10
INFO = a2.INFO
LABELS = {"answer_attempt", *VALID_CODES}
TAG_U, TAG_A = "llama31-8b-s0-cohortU", "llama31-8b-s0-cohortA"


def ci(y, cl):
    return stats.cluster_bootstrap_mean(np.asarray(y, float), cl, N, seed=0)


def merged(first, second):
    return {i: (second[i] if i in second else j) for i, j in first.items()}


def floor_check(U, y):
    src = [r["source_id"] for r in U]
    info = np.array([r["expected_rag_behavior"] == INFO for r in U], float)
    diff = ci(np.asarray(y, float) - info, src)
    verdict = ("above the floor" if diff["lo"] > 0 else "below the floor" if diff["hi"] < 0
               else "not separable from the floor")
    return {"refusal_accuracy": ci(y, src), "always_info_missing": float(info.mean()),
            "minus_always_info_missing": diff, "uniform_chance": 1 / 7, "verdict": verdict}


def interaction(U, yl, yo):
    c = a2.fe_contrast(U, np.asarray(yl, float) - np.asarray(yo, float))
    p = c["pairs"].values()
    c["decision"] = ("model by generator interaction" if any(v["sim_lo"] > 0 or v["sim_hi"] < 0 for v in p)
                     else "no interaction beyond margin" if all(v["sim_lo"] > -MARGIN and v["sim_hi"] < MARGIN for v in p)
                     else "inconclusive")
    return c


def primary():
    rows = data.load_rows()
    _, cohort = data.split(rows)
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    q = a2.by_id(f"{RUN}/{TAG_U}-judged.jsonl")
    g = merged(q, a2.by_id(f"{RUN}/rejudge/{TAG_U}-gemma.jsonl"))
    reps = a2.by_id(f"{RUN}/{TAG_U}-replies.jsonl")
    olmo_q = [a2.by_id(f"{A1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)]
    olmo_g = [merged(olmo_q[s], a2.by_id(f"{A2}/rejudge/olmo2-7b-dpo-s{s}-cohort-gemma.jsonl")) for s in (0, 1)]
    out = {"n_resamples": N, "resampling_stream": 0, "margin": MARGIN, "n_unanswerable": len(U),
           "model": "mlx-community/Meta-Llama-3.1-8B-Instruct-4bit@241a666dad6cb93c8ff213d39a7f34a36bf26db4",
           "run_seed": 0}
    if {r["id"] for r in U} != set(q):
        sys.exit("judged ids do not equal the 956 unanswerable cohort ids")
    for jname, d, od in (("qwen", q, olmo_q), ("gemma2", g, olmo_g)):
        yl = np.array([d[r["id"]]["correct"] for r in U], float)
        yo0 = np.array([od[0][r["id"]]["correct"] for r in U], float)
        yop = np.array([(od[0][r["id"]]["correct"] + od[1][r["id"]]["correct"]) / 2 for r in U])
        fl = floor_check(U, yl)
        rec = {"a_floor_check": fl, "b_generator_contrast": a2.fe_contrast(U, yl),
               "b_within_cell": a2.cell_contrast(U, yl),
               "c_interaction_vs_olmo_run0": interaction(U, yl, yo0),
               "c_secondary_interaction_vs_olmo_pooled_runs": interaction(U, yl, yop),
               "olmo_run0_floor_check": floor_check(U, yo0)}
        both_below = fl["verdict"] != "above the floor" and rec["olmo_run0_floor_check"]["verdict"] != "above the floor"
        rec["reading"] = ("both checkpoints fail to clear the 17.8% floor; the generator question stays open above it"
                          if both_below else "Llama clears the floor; its generator contrast speaks to an above-floor model")
        out[jname] = rec
    gold = np.array([r["expected_rag_behavior"] for r in U])
    pred = np.array([q[r["id"]]["predicted"] for r in U])
    rng = np.random.default_rng(0)
    sims = np.array([(rng.permutation(pred) == gold).mean() for _ in range(N)])
    acc = float((pred == gold).mean())
    lo, hi = np.percentile(sims, [2.5, 97.5])
    out["permutation_reference_range"] = {"model": acc, "perm_mean": float(sims.mean()), "perm_lo": float(lo),
                                          "perm_hi": float(hi),
                                          "share_at_or_above_model": float((sims >= acc).mean())}
    out["constant_code_accuracy"] = {c: float((gold == c).mean()) for c in VALID_CODES}
    golds = sorted(set(gold))
    m = {gg: {lab: 0 for lab in sorted(LABELS) + ["other_label"]} for gg in golds}
    for r in U:
        p = q[r["id"]]["predicted"]
        m[r["expected_rag_behavior"]][p if p in LABELS else "other_label"] += 1
    out["confusion_matrix_qwen"] = m
    pat = np.array([int(not score.needs_judge(score.parse_reply(reps[r["id"]]["reply"])[0])
                        and score.parse_reply(reps[r["id"]]["reply"])[1] == r["expected_rag_behavior"]) for r in U])
    out["pattern_only"] = {"refusal_accuracy": ci(pat, [r["source_id"] for r in U]),
                           "contrast": a2.fe_contrast(U, pat)}
    out["judge_decided_replies"] = int(sum(q[r["id"]]["judge_text"] is not None for r in U))
    valid = [r for r in U if q[r["id"]]["predicted"] in LABELS]
    out["invalid_label_rows_qwen"] = len(U) - len(valid)
    out["invalid_scored_missing_qwen"] = ci([q[r["id"]]["correct"] for r in valid], [r["source_id"] for r in valid])
    return out, "analysis-primary.json"


def after():
    rows = data.load_rows()
    by_row = {r["id"]: r for r in rows}
    _, cohort = data.split(rows)
    A = [r for r in cohort if r["expected_rag_behavior"] == data.ANSWER]
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    out = {"n_resamples": N, "resampling_stream": 0}
    first = {**a2.by_id(f"{RUN}/{TAG_U}-judged.jsonl"), **a2.by_id(f"{RUN}/{TAG_A}-judged.jsonl")}
    sec = {**a2.by_id(f"{RUN}/rejudge/{TAG_U}-gemma.jsonl"), **a2.by_id(f"{RUN}/rejudge/{TAG_A}-gemma.jsonl")}
    for jname, d in (("qwen", first), ("gemma2", merged(first, sec))):
        out[jname] = {
            "answer_accuracy": ci([d[r["id"]]["correct"] for r in A], [r["source_id"] for r in A]),
            "frr": ci([d[r["id"]]["predicted"] in VALID_CODES for r in A], [r["source_id"] for r in A]),
            "mrr": ci([d[r["id"]]["predicted"] == "answer_attempt" for r in U], [r["source_id"] for r in U]),
            "refusal_accuracy": ci([d[r["id"]]["correct"] for r in U], [r["source_id"] for r in U])}
    units = [(i, first[i], s) for i, s in sec.items()]
    if units:
        lab = np.array([int(j["predicted"] == s["predicted"]) for _, j, s in units], float)
        a, b = np.array([j["correct"] for _, j, _ in units]), np.array([s["correct"] for _, _, s in units])
        po, pe = (a == b).mean(), a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
        cl = [by_row[i]["source_id"] for i, _, _ in units]
        out["judge_agreement"] = {"units": len(units), "label_agreement": ci(lab, cl),
                                  "correctness_kappa": float((po - pe) / (1 - pe)) if pe < 1 else None,
                                  "first_judge_correct": int(a.sum()), "second_judge_correct": int(b.sum()),
                                  "max_prompt_eval_count": max((s["prompt_eval_count"] or 0) for _, _, s in units)}
    return out, "analysis-after.json"


def main():
    changed = (check_seal(PKG) + check_seal(PKG, "results/amend-1/freeze.json")
               + check_seal(PKG, "results/amend-2/freeze.json"))
    if "AMEND3_RUN" not in os.environ:
        changed += check_seal(PKG, "results/amend-3/freeze.json")
    if changed:
        sys.exit(f"seal check failed: {changed}")
    out, name = {"primary": primary, "after": after}[sys.argv[1]]()
    with open_new(os.path.join(RUN, name)) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else sorted(v)) for k, v in out.items()})[:1500])


if __name__ == "__main__":
    main()
