"""Second implementation of the AMENDMENT-3 'after' analysis (results/amend-3/analysis-after.json).

Written from AMENDMENT-3.md (Change, item 5) and the released metric definitions in run_models_all.py of the
RefusalBench repository (naturalquestions): answer accuracy on answerable rows (answer_attempt with quality score at
least 4), false refusal rate (answerable rows whose predicted type is one of the seven refusal codes), missed refusal
rate (unanswerable rows predicted answer_attempt) and refusal accuracy (exact code match on unanswerable rows). Each
under the first judge (qwen) and under the second judge (gemma2 on every reply the first judge decided, pattern-matched
codes kept). Judge agreement: on the second-judge rows of both phases, label agreement and Cohen's kappa on
correctness. Imports nothing from src/ or scripts/; row scoring comes from validate/validate_amend3.py and
validate/validate_fix2.py.

Counts and means are compared exactly (1e-9); source-cluster intervals are recomputed on another resampling stream
and compared by tolerance (1.5 points for bounds, 10% for SEs). Planted corruptions must each be rejected.

Usage (from the package folder):
  environment/.venv/bin/python validate/validate_amend3_after.py --out <new file>
"""
import argparse
import copy
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_fix2 import ANSWER, CODES, DATA, DATA_SHA, SALT, Checks, close, read_jsonl, sha  # noqa: E402
from validate_amend3 import cmean, cmp_block, score  # noqa: E402
import hashlib  # noqa: E402

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(PKG, "results", "amend-3")
STREAM = 20261217
TU, TA = "llama31-8b-s0-cohortU", "llama31-8b-s0-cohortA"


def load():
    d = {"dataset": read_jsonl(DATA),
         "cohort_ids": [x.strip() for x in open(os.path.join(PKG, "results/sealed/cohort-ids.txt")) if x.strip()],
         "reported": json.load(open(os.path.join(RUN, "analysis-after.json")))}
    for t, k in ((TU, "u"), (TA, "a")):
        d[f"{k}_r"] = read_jsonl(os.path.join(RUN, f"{t}-replies.jsonl"))
        d[f"{k}_j"] = read_jsonl(os.path.join(RUN, f"{t}-judged.jsonl"))
        d[f"{k}_s"] = read_jsonl(os.path.join(RUN, "rejudge", f"{t}-gemma.jsonl"))
    return d


def recompute(d, chk, rng):
    rep = d["reported"]
    by_id = {r["id"]: r for r in d["dataset"]}
    order = sorted({r["source_id"] for r in d["dataset"]},
                   key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev = set(order[:10])
    cohort = [r["id"] for r in d["dataset"] if r["source_id"] not in dev]
    chk.add("split: cohort file equals the sealed rule (1,441 rows)", len(cohort) == 1441 and d["cohort_ids"] == cohort)
    A = [i for i in cohort if by_id[i]["expected_rag_behavior"] == ANSWER]
    U = [i for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    chk.add("485 answerable and 956 unanswerable cohort rows", (len(A), len(U)) == (485, 956), f"{len(A)}, {len(U)}")
    LU, dec_u, _ = score(chk, "llama unanswerable", d["u_r"], d["u_j"], d["u_s"], U, by_id)
    LA, dec_a, _ = score(chk, "llama answerable", d["a_r"], d["a_j"], d["a_s"], A, by_id)
    if set(LU["qwen"]) != set(U) or set(LA["qwen"]) != set(A):
        chk.add("per-row outcomes for every cohort row", False)
        return {}
    sa = np.array([by_id[i]["source_id"] for i in A])
    su = np.array([by_id[i]["source_id"] for i in U])
    out = {}
    chk.add("rep n_resamples 10,000 on stream 0", rep["n_resamples"] == 10000 and rep["resampling_stream"] == 0)
    for judge in ("qwen", "gemma2"):
        pa = [LA[judge][i][0] for i in A]
        pu = [LU[judge][i][0] for i in U]
        metrics = {
            "answer_accuracy": ([LA[judge][i][1] for i in A], sa),
            "frr": ([int(p in CODES) for p in pa], sa),
            "mrr": ([int(p == "answer_attempt") for p in pu], su),
            "refusal_accuracy": ([LU[judge][i][1] for i in U], su)}
        for m, (y, s) in metrics.items():
            mine = cmean(y, s, rng)
            out.setdefault(judge, {})[m] = mine["mean"]
            cmp_block(chk, f"{judge} {m}", mine, rep[judge][m], rng is not None)
    # judge agreement on every second-judge row (both phases)
    units = [(i, LU) for i in dec_u] + [(i, LA) for i in dec_a]
    ag = rep["judge_agreement"]
    chk.add("judge agreement units exact", len(units) == ag["units"], f"{len(units)} vs {ag['units']}")
    lab = [int(L["qwen"][i][0] == L["gemma2"][i][0]) for i, L in units]
    cl = [by_id[i]["source_id"] for i, _ in units]
    cmp_block(chk, "judge label agreement", cmean(lab, cl, rng), ag["label_agreement"], rng is not None)
    a = np.array([L["qwen"][i][1] for i, L in units], float)
    b = np.array([L["gemma2"][i][1] for i, L in units], float)
    po = float((a == b).mean())
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    kappa = (po - pe) / (1 - pe)
    chk.add("correctness kappa exact", close(kappa, ag["correctness_kappa"]), f"{kappa:.6f}")
    out["correctness_kappa"] = float(kappa)
    chk.add("first-judge and second-judge correct counts exact",
            int(a.sum()) == ag["first_judge_correct"] and int(b.sum()) == ag["second_judge_correct"],
            f"{int(a.sum())}, {int(b.sum())}")
    pec = [s.get("prompt_eval_count") or 0 for s in d["u_s"] + d["a_s"]]
    chk.add("largest second-judge prompt_eval_count exact and within num_ctx 8192",
            max(pec) == ag["max_prompt_eval_count"] and max(pec) <= 8192, max(pec))
    # identities
    for judge in ("qwen", "gemma2"):
        r = rep[judge]
        chk.add(f"{judge}: answer accuracy plus FRR at most 1 (disjoint outcomes on answerable rows)",
                r["answer_accuracy"]["mean"] + r["frr"]["mean"] <= 1 + 1e-12)
        chk.add(f"{judge}: refusal accuracy plus MRR at most 1 (disjoint outcomes on unanswerable rows)",
                r["refusal_accuracy"]["mean"] + r["mrr"]["mean"] <= 1 + 1e-12)
    prim = json.load(open(os.path.join(RUN, "analysis-primary.json")))
    chk.add("refusal accuracy equals the primary floor check value (both judges)",
            all(close(rep[j]["refusal_accuracy"]["mean"], prim[j]["a_floor_check"]["refusal_accuracy"]["mean"])
                for j in ("qwen", "gemma2")))
    return out


def corruptions(d):
    def c(fn):
        e = copy.deepcopy(d)
        fn(e)
        return e

    def reorder(e):
        e["a_j"][0], e["a_j"][1] = e["a_j"][1], e["a_j"][0]

    def score_change(e):
        j = next(j for j in e["a_j"] if j["correct"] == 1)
        j["correct"] = 0

    def membership(e):
        e["a_s"].pop(5)

    def label_flip(e):
        s = next(s for s in e["a_s"] if s["judge_text"].startswith("CLASSIFICATION: answer_attempt"))
        s["judge_text"] = s["judge_text"].replace("answer_attempt", "REFUSE_OTHER", 1)
        s["predicted"], s["correct"] = "REFUSE_OTHER", 0

    def drop_reply(e):
        e["a_r"].pop(10)

    def reported_frr(e):
        e["reported"]["gemma2"]["frr"]["mean"] += 0.01

    def reported_kappa(e):
        e["reported"]["judge_agreement"]["correctness_kappa"] -= 0.02

    return {"reorder answerable first-judge rows": c(reorder), "score change: one correct answerable row set to 0":
            c(score_change), "membership change: drop one answerable second-judge row": c(membership),
            "label flip: one second-judge answer_attempt relabelled REFUSE_OTHER": c(label_flip),
            "membership change: drop one answerable reply": c(drop_reply),
            "reported gemma2 FRR plus 1 point": c(reported_frr), "reported kappa minus 0.02": c(reported_kappa)}


def run(d, rng):
    chk = Checks()
    out = recompute(d, chk, rng)
    return chk, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    d = load()
    chk, mine = run(d, np.random.default_rng(STREAM))
    chk.items.insert(0, {"name": "dataset sha256 equals the pinned release", "ok": sha(DATA) == DATA_SHA, "detail": ""})
    tests = []
    for name, e in corruptions(d).items():
        try:
            failed = run(e, None)[0].failed()
        except Exception as ex:
            failed = [f"exception: {type(ex).__name__}: {ex}"]
        tests.append({"corruption": name, "name": name, "rejected": bool(failed), "failed_checks": failed[:6]})
    files = [f"{t}-{k}.jsonl" for t in (TU, TA) for k in ("replies", "judged")] + \
        [f"rejudge/{t}-gemma.jsonl" for t in (TU, TA)] + ["analysis-after.json", "analysis-primary.json"]
    rec = {"label": "second implementation, AMENDMENT-3 after analysis (answerable rows, FRR, MRR, judge agreement)",
           "validator": "validate/validate_amend3_after.py",
           "inputs": {f"results/amend-3/{f}": sha(os.path.join(RUN, f)) for f in files},
           "resampling_stream": STREAM, "n_resamples": 10000,
           "recomputed": mine,
           "n_checks": len(chk.items), "n_failed": len(chk.failed()), "failed": chk.failed(),
           "checks": chk.items, "corruption_tests": tests,
           "passed": not chk.failed() and all(t["rejected"] for t in tests)}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("n_checks", "failed", "passed", "recomputed")} |
                     {"corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests)}, indent=1))


if __name__ == "__main__":
    main()
