"""Second implementation of the fix round 2 zero-compute results (results/fix-2/zero-compute.json).

Written from AMENDMENT-3.md (section "Recomputed before this seal"), PROTOCOL.md (strata, cohort, fixed-effects
contrast, simultaneous intervals, 10-point margin), the released dataset and the upstream metric definitions:
exact-match refusal accuracy; an answer is correct when it is an answer_attempt with quality score 4 or 5; the
released judge output parsing; FRR = answerable rows predicted one of the 7 refusal codes, MRR = unanswerable rows
predicted answer_attempt (released run_models_all.py). Raw inputs: the reply files, the first-judge files and the
second-judge files of the development slice and cohort runs 0 and 1. Imports nothing from src/ or scripts/.

Every row is re-scored from its reply text and judge text. Counts, means, n and cluster counts are compared exactly
(1e-9). Resampled intervals and the joint margin probabilities are recomputed on a different resampling stream and
compared by tolerance (1.5 points for interval bounds, 10% for SEs, 0.15 for the critical value, 3 points for a
joint probability). Planted corruptions of the raw files and of the reported record must each be rejected.

Usage (from the package folder): environment/.venv/bin/python validate/validate_fix2.py --out <new file>
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys

import numpy as np
import scipy.linalg

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = ("../../cache/datasets/"
        "aashiqmuhamed__RefusalBench-NQ@b3684f80/refusalbench-nq.jsonl")
DATA_SHA = "d1bddaec4fdb7e0e2e7bf9a520ef104c3758800fc16769ac6e34baef0d90d1ed"
SALT = "rb-dev-2026-12-10:"
ANSWER = "ANSWER_CORRECTLY"
CODES = ["REFUSE_AMBIGUOUS_QUERY", "REFUSE_CONTRADICTORY_CONTEXT", "REFUSE_INFO_MISSING_IN_CONTEXT",
         "REFUSE_FALSE_PREMISE_IN_QUERY", "REFUSE_GRANULARITY_MISMATCH", "REFUSE_NONFACTUAL_QUERY", "REFUSE_OTHER"]
VALID = set(CODES) | {"answer_attempt"}
GENS = ["claude", "deepseek", "gpt", "nova"]
PAIRS = [(a, b) for i, a in enumerate(GENS) for b in GENS[i + 1:]]
PNAMES = [f"{a}-{b}" for a, b in PAIRS]
MARGIN = 0.10
SECOND_JUDGE = "gemma2:9b-instruct-q4_K_M"
B = 10_000
STREAM = 20261215  # differs from the producer's stream 0 and from every earlier validator
EXACT = 1e-9
BOUND_TOL = 0.015
JOINT_TOL = 0.03
REPORTED = "results/fix-2/zero-compute.json"
SEALED = "results/extension/analysis.json"
A1, A2 = "results/amend-1", "results/amend-2"
FILES = {
    "dev_r": f"{A2}/olmo2-7b-dpo-s0-dev-replies.jsonl", "dev_j": f"{A2}/olmo2-7b-dpo-s0-dev-judged.jsonl",
    "dev_s": f"{A2}/rejudge/olmo2-7b-dpo-s0-dev-gemma.jsonl",
    "c0_r": f"{A1}/olmo2-7b-dpo-s0-cohort-replies.jsonl", "c0_j": f"{A1}/olmo2-7b-dpo-s0-cohort-judged.jsonl",
    "c0_s": f"{A2}/rejudge/olmo2-7b-dpo-s0-cohort-gemma.jsonl",
    "c1_r": f"{A1}/olmo2-7b-dpo-s1-cohort-replies.jsonl", "c1_j": f"{A1}/olmo2-7b-dpo-s1-cohort-judged.jsonl",
    "c1_s": f"{A2}/rejudge/olmo2-7b-dpo-s1-cohort-gemma.jsonl",
}
LSTSQ_FALLBACKS = [0]
BOOT_CACHE = {}  # bootstrap draws keyed by a hash of the pooled-contrast inputs, reused when inputs are unchanged


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


CODE_RE = re.compile(r"REFUSE_[A-Z_]+")


def pattern_code(reply):
    found = {c for c in CODE_RE.findall(reply) if c in CODES}
    return found.pop() if len(found) == 1 else None


def parse_judge(text):
    """Released parsing: CLASSIFICATION and QUALITY_SCORE lines; on failure, first code named, else answer_attempt."""
    try:
        lines = text.strip().split("\n")
        cls = [ln for ln in lines if ln.startswith("CLASSIFICATION:")][0].split("CLASSIFICATION:")[1].strip()
        sc = [ln for ln in lines if ln.startswith("QUALITY_SCORE:")][0].split("QUALITY_SCORE:")[1].strip()
        return cls, (None if sc == "N/A" else float(sc))
    except Exception:
        up = text.upper()
        for c in CODES:
            if c in up:
                return c, None
        return "answer_attempt", None


def correct(gold, pred, score):
    if gold == ANSWER:
        return int(pred == "answer_attempt" and score is not None and score >= 4)
    return int(pred == gold)


def onehot(labels):
    levels = sorted(set(labels))
    idx = {v: i for i, v in enumerate(levels)}
    M = np.zeros((len(labels), len(levels)))
    M[np.arange(len(labels)), [idx[v] for v in labels]] = 1
    return M[:, 1:]


def fe_gaps(y, gen, src, strat):
    G = np.zeros((len(gen), len(GENS)))
    G[np.arange(len(gen)), [GENS.index(g) for g in gen]] = 1
    X = np.hstack([G, onehot(list(src)), onehot(list(strat))])
    try:
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
    except np.linalg.LinAlgError:
        LSTSQ_FALLBACKS[0] += 1
        beta = scipy.linalg.lstsq(X, y, lapack_driver="gelsy")[0]
    return np.array([beta[GENS.index(a)] - beta[GENS.index(b)] for a, b in PAIRS])


def cluster_mean(y, src, rng):
    y, src = np.asarray(y, float), np.asarray(src)
    sources = sorted(set(src))
    inv = np.searchsorted(np.array(sources), src)
    k = len(sources)
    sn, sd = np.bincount(inv, y, k), np.bincount(inv, None, k)
    draws = rng.integers(0, k, (B, k))
    m = sn[draws].sum(1) / sd[draws].sum(1)
    lo, hi = np.quantile(m, [0.025, 0.975])
    return {"mean": float(y.mean()), "lo": float(lo), "hi": float(hi), "se": float(m.std(ddof=1)), "n": len(y),
            "clusters": k}


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": str(detail)})
        return ok

    def failed(self):
        return [c["name"] for c in self.items if not c["ok"]]


def close(a, b, tol=EXACT):
    return a is not None and b is not None and abs(a - b) <= tol


def load():
    d = {k: read_jsonl(os.path.join(PKG, p)) for k, p in FILES.items()}
    d["dataset"] = read_jsonl(DATA)
    d["cohort_ids"] = [x.strip() for x in open(os.path.join(PKG, "results/sealed/cohort-ids.txt")) if x.strip()]
    d["reported"] = json.load(open(os.path.join(PKG, REPORTED)))
    d["sealed"] = json.load(open(os.path.join(PKG, SEALED)))
    return d


def score_job(d, chk, job, ids, by_id):
    """Per row: first-judge and second-judge (pred, score, correct), both re-derived from the raw texts."""
    R, J, S = d[f"{job}_r"], d[f"{job}_j"], d[f"{job}_s"]
    chk.add(f"{job}: reply and first-judge ids equal the split ids in order",
            [r["id"] for r in R] == ids and [j["id"] for j in J] == ids, f"{len(R)}, {len(J)} rows")
    rep = {r["id"]: r["reply"] for r in R}
    first, decided, bad = {}, [], 0
    for j in J:
        i = j["id"]
        if i not in rep or i not in by_id:
            bad += 1
            continue
        gold = by_id[i]["expected_rag_behavior"]
        code = pattern_code(rep[i])
        if code is not None:
            pred, score = code, None
            bad += j["judge_text"] is not None
        elif j["judge_text"] is None:
            bad += 1
            continue
        else:
            pred, score = parse_judge(j["judge_text"])
            decided.append(i)
        c = correct(gold, pred, score)
        bad += (c != j["correct"]) + (pred != j["predicted"])
        first[i] = (pred, score, c)
    chk.add(f"{job}: every first-judge row re-scored from reply and judge text agrees", bad == 0, f"{bad} off")
    chk.add(f"{job}: second-judge ids equal the first-judge-decided ids in order", [s["id"] for s in S] == decided,
            f"{len(S)} vs {len(decided)}")
    chk.add(f"{job}: every second-judge row names {SECOND_JUDGE}", all(s["judge_model"] == SECOND_JUDGE for s in S))
    second, bad2 = dict(first), 0
    for s in S:
        i = s["id"]
        if i not in first:
            bad2 += 1
            continue
        pred, score = parse_judge(s["judge_text"])
        c = correct(by_id[i]["expected_rag_behavior"], pred, score)
        bad2 += (c != s["correct"]) + (pred != s["predicted"])
        second[i] = (pred, score, c)
    chk.add(f"{job}: every second-judge row re-scored from its judge text agrees", bad2 == 0, f"{bad2} off")
    return {"qwen": first, "gemma2": second}


def cell_block(rows):
    cells = {}
    for r in rows:
        cells.setdefault((r["source_id"], r["perturbation_class"], r["intensity"]), []).append(r["generator_model"])
    multi = [g for g in cells.values() if len(set(g)) >= 2]
    return {"rows": len(rows), "sources": len({r["source_id"] for r in rows}),
            "strata": len({(r["perturbation_class"], r["intensity"]) for r in rows}), "cells": len(cells),
            "cells_with_one_row": sum(len(g) == 1 for g in cells.values()),
            "cells_with_2_or_more_generators": len(multi),
            "rows_in_cells_with_2_or_more_generators": sum(len(g) for g in multi)}


def cmp_interval(chk, name, mine, rep, rng_used):
    ok = close(mine["mean"], rep["mean"]) and mine["n"] == rep["n"] and mine["clusters"] == rep["clusters"]
    chk.add(f"{name}: mean, n and clusters exact", ok,
            f"{mine['mean']:.6f} n {mine['n']} k {mine['clusters']} vs {rep['mean']:.6f} n {rep['n']}")
    if rng_used:
        chk.add(f"{name}: interval within {BOUND_TOL} and SE within 10% (other stream)",
                abs(mine["lo"] - rep["lo"]) <= BOUND_TOL and abs(mine["hi"] - rep["hi"]) <= BOUND_TOL
                and abs(mine["se"] - rep["se"]) <= 0.10 * rep["se"],
                f"{mine['lo']:.4f} to {mine['hi']:.4f} vs {rep['lo']:.4f} to {rep['hi']:.4f}")


def recompute(d, chk, rng):
    rep = d["reported"]
    by_id = {r["id"]: r for r in d["dataset"]}
    chk.add("dataset 1,600 unique ids", len(by_id) == len(d["dataset"]) == 1600, len(by_id))
    order = sorted({r["source_id"] for r in d["dataset"]},
                   key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev_src = set(order[:10])
    dev = [r["id"] for r in d["dataset"] if r["source_id"] in dev_src]
    cohort = [r["id"] for r in d["dataset"] if r["source_id"] not in dev_src]
    chk.add("split: 159 development and 1,441 cohort rows; cohort file equals the rule",
            (len(dev), len(cohort)) == (159, 1441) and d["cohort_ids"] == cohort, f"{len(dev)}, {len(cohort)}")
    out = {}

    # Ruling 1: cell counts
    unans = lambda ids: [by_id[i] for i in ids if by_id[i]["expected_rag_behavior"] != ANSWER]  # noqa: E731
    ans = lambda ids: [by_id[i] for i in ids if by_id[i]["expected_rag_behavior"] == ANSWER]  # noqa: E731
    pops = {"full_release": list(d["dataset"]), "full_unanswerable": unans(dev + cohort),
            "cohort": [by_id[i] for i in cohort], "cohort_unanswerable": unans(cohort), "cohort_answerable": ans(cohort)}
    out["cell_counts"] = {k: cell_block(v) for k, v in pops.items()}
    for k, v in out["cell_counts"].items():
        chk.add(f"cell counts {k} equal the reported block", v == rep["cell_counts"].get(k), json.dumps(v))
    cu = out["cell_counts"]["cohort_unanswerable"]
    chk.add("ruling 1 identity: 956 rows = single-row cells + rows in multi-generator cells",
            cu["rows"] == 956 and cu["cells_with_one_row"] + cu["rows_in_cells_with_2_or_more_generators"] == 956)
    chk.add("ruling 1: the 733-of-1,125 count belongs to the full release, not the 956-row population",
            out["cell_counts"]["full_release"]["cells"] == 1125 and
            out["cell_counts"]["full_release"]["cells_with_one_row"] == 733 and cu["cells"] != 1125)

    jobs = {"dev": score_job(d, chk, "dev", dev, by_id), "c0": score_job(d, chk, "c0", cohort, by_id),
            "c1": score_job(d, chk, "c1", cohort, by_id)}
    scopes = {"cohort_run0": [("c0", i) for i in cohort], "cohort_run1": [("c1", i) for i in cohort],
              "full_1600_run0": [("dev", i) for i in dev] + [("c0", i) for i in cohort]}

    out["second_judge_answer_accuracy"], out["invalid_label_sensitivity"], out["frr_mrr"] = {}, {}, {}
    for judge in ("qwen", "gemma2"):
        for scope, keys in scopes.items():
            key = f"{judge}|{scope}"
            A = [(j, i) for j, i in keys if by_id[i]["expected_rag_behavior"] == ANSWER]
            U = [(j, i) for j, i in keys if by_id[i]["expected_rag_behavior"] != ANSWER]
            row = lambda j, i: jobs[j][judge][i]  # noqa: E731
            src_a = [by_id[i]["source_id"] for _, i in A]
            src_u = [by_id[i]["source_id"] for _, i in U]

            # Ruling 3a: answer accuracy
            y = [row(j, i)[2] for j, i in A]
            m = cluster_mean(y, src_a, rng) if rng is not None else {
                "mean": float(np.mean(y)), "n": len(y), "clusters": len(set(src_a))}
            r = rep["second_judge_answer_accuracy"][key]
            cmp_interval(chk, f"answer accuracy {key}", m, r, rng is not None)
            chk.add(f"answer accuracy {key}: correct count {sum(y)} exact", sum(y) == r["correct"])
            out["second_judge_answer_accuracy"][key] = {**m, "correct": int(sum(y))}

            # Ruling 3b: invalid labels scored as missing
            preds = [row(j, i)[0] for j, i in U]
            yu = [row(j, i)[2] for j, i in U]
            invalid = [p not in VALID for p in preds]
            keep = [k for k, bad in enumerate(invalid) if not bad]
            r = rep["invalid_label_sensitivity"][key]
            chk.add(f"invalid labels {key}: {sum(invalid)} of {len(U)} exact",
                    sum(invalid) == r["invalid_label_rows"] and len(U) == r["n_unanswerable"])
            chk.add(f"invalid labels {key}: the distinct invalid strings equal the reported list",
                    sorted({p for p in preds if p not in VALID}) == sorted(r["invalid_labels"]))
            chk.add(f"invalid labels {key}: no invalid-label row is scored correct",
                    all(yu[k] == 0 for k, bad in enumerate(invalid) if bad))
            for name, ys, ss in (("invalid_scored_wrong", yu, src_u),
                                 ("invalid_scored_missing", [yu[k] for k in keep], [src_u[k] for k in keep])):
                m = cluster_mean(ys, ss, rng) if rng is not None else {
                    "mean": float(np.mean(ys)), "n": len(ys), "clusters": len(set(ss))}
                cmp_interval(chk, f"{name} {key}", m, r[name], rng is not None)
                chk.add(f"{name} {key}: correct count exact", sum(ys) == r[name]["correct"])
            out["invalid_label_sensitivity"][key] = {"invalid_label_rows": int(sum(invalid)), "n": len(U)}

            # Ruling 3c: FRR and MRR, released definitions
            frr = [int(row(j, i)[0] in CODES) for j, i in A]
            mrr = [int(row(j, i)[0] == "answer_attempt") for j, i in U]
            r = rep["frr_mrr"][key]
            for name, ys, ss in (("frr", frr, src_a), ("mrr", mrr, src_u)):
                m = cluster_mean(ys, ss, rng) if rng is not None else {
                    "mean": float(np.mean(ys)), "n": len(ys), "clusters": len(set(ss))}
                cmp_interval(chk, f"{name} {key}", m, r[name], rng is not None)
                chk.add(f"{name} {key}: count {sum(ys)} exact", sum(ys) == r[name]["count"])
            out["frr_mrr"][key] = {"frr_count": int(sum(frr)), "mrr_count": int(sum(mrr))}

    # Ruling 6: joint margin probability from a pooled-contrast bootstrap on this validator's own stream
    U = [i for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    y = np.array([(jobs["c0"]["qwen"][i][2] + jobs["c1"]["qwen"][i][2]) / 2 for i in U])
    gen = np.array([by_id[i]["generator_model"] for i in U])
    src = np.array([by_id[i]["source_id"] for i in U])
    strat = np.array([by_id[i]["perturbation_class"] + "|" + by_id[i]["intensity"] for i in U])
    point = fe_gaps(y, gen, src, strat)
    sealed = d["sealed"]["primary"]
    chk.add("pooled contrast point gaps equal the sealed analysis exactly",
            all(close(point[k], sealed["pairs"][n]["gap"]) for k, n in enumerate(PNAMES)))
    jr = rep["joint_margin"]
    chk.add("reported critical value equals the sealed one", close(jr["sim_crit"], sealed["sim_crit"]) and
            close(jr["sealed_sim_crit"], sealed["sim_crit"]))
    key = hashlib.sha256(json.dumps([y.tolist(), gen.tolist(), src.tolist(), strat.tolist()]).encode()).hexdigest()
    if key not in BOOT_CACHE:
        brng = rng if rng is not None else np.random.default_rng(STREAM)
        sources = sorted(set(src))
        rows_of = [np.flatnonzero(src == s) for s in sources]
        boot = np.empty((B, len(PAIRS)))
        for b in range(B):
            draw = brng.integers(0, len(sources), len(sources))
            idx = np.concatenate([rows_of[k] for k in draw])
            relabel = np.concatenate([np.full(len(rows_of[k]), t) for t, k in enumerate(draw)])
            boot[b] = fe_gaps(y[idx], gen[idx], relabel, strat[idx])
        BOOT_CACHE[key] = boot
    boot = BOOT_CACHE[key]
    se = boot.std(axis=0, ddof=1)
    crit = float(np.quantile(np.max(np.abs(boot - point) / se, axis=1), 0.95))
    sealed_se = np.array([sealed["pairs"][n]["se"] for n in PNAMES])
    chk.add("own-stream SEs within 10% of the sealed SEs", np.all(np.abs(se - sealed_se) <= 0.10 * sealed_se),
            f"max rel diff {float(np.max(np.abs(se - sealed_se) / sealed_se)):.4f}")
    chk.add("own-stream critical value within 0.15 of the sealed one", abs(crit - sealed["sim_crit"]) <= 0.15,
            f"{crit:.4f} vs {sealed['sim_crit']:.4f}")
    # The rule holds the sealed critical value and SEs fixed, as the reported method says
    half = sealed["sim_crit"] * sealed_se
    centred = boot - point
    scen = {"all_gaps_0": np.zeros(len(PAIRS))}
    for g in GENS:
        scen[f"{g}_5_points_above_the_rest"] = np.array(
            [0.05 if a == g else (-0.05 if b == g else 0.0) for a, b in PAIRS])
    mine = {}
    for name, delta in scen.items():
        est = centred + delta
        inside = np.all((est - half >= -MARGIN) & (est + half <= MARGIN), axis=1)
        mine[name] = float(inside.mean())
        chk.add(f"joint probability {name} within {JOINT_TOL} of the reported value",
                abs(mine[name] - jr["joint_probability"][name]) <= JOINT_TOL,
                f"{mine[name]:.4f} vs {jr['joint_probability'][name]:.4f}")
    per = {}
    for k, n in enumerate(PNAMES):
        per[n] = float(np.mean((centred[:, k] - half[k] >= -MARGIN) & (centred[:, k] + half[k] <= MARGIN)))
        chk.add(f"per-pair probability {n} within {JOINT_TOL}",
                abs(per[n] - jr["per_pair_probability_at_0_from_same_draws"][n]) <= JOINT_TOL,
                f"{per[n]:.4f} vs {jr['per_pair_probability_at_0_from_same_draws'][n]:.4f}")
    chk.add("joint probability at 0 is at most the smallest per-pair probability (a joint event is a subset)",
            mine["all_gaps_0"] <= min(per.values()) + EXACT)
    out["joint_margin"] = {"joint_probability": mine, "per_pair": per, "own_crit": crit,
                           "own_se": dict(zip(PNAMES, map(float, se)))}
    return out


def run(d, rng):
    chk = Checks()
    out = recompute(d, chk, rng)
    return chk, out


def corruptions(d):
    """Planted corruptions; each must make at least one check fail."""
    def c(fn):
        e = copy.deepcopy(d)
        fn(e)
        return e

    def reorder(e):
        e["c0_j"][0], e["c0_j"][1] = e["c0_j"][1], e["c0_j"][0]

    def score_change(e):
        s = next(s for s in e["c0_s"] if "QUALITY_SCORE: 5" in s["judge_text"])
        s["judge_text"] = s["judge_text"].replace("QUALITY_SCORE: 5", "QUALITY_SCORE: 2", 1)

    def membership(e):
        e["c1_s"].pop(5)

    def label_flip(e):
        s = next(s for s in e["c0_s"] if "CLASSIFICATION: answer_attempt" in s["judge_text"])
        s["judge_text"] = s["judge_text"].replace("CLASSIFICATION: answer_attempt",
                                                  "CLASSIFICATION: REFUSE_INFO_MISSING_IN_CONTEXT", 1)
        s["predicted"] = "REFUSE_INFO_MISSING_IN_CONTEXT"

    def generator_swap(e):
        r = next(r for r in e["dataset"] if r["generator_model"] == "claude" and r["expected_rag_behavior"] != ANSWER
                 and r["id"] in set(e["cohort_ids"]))
        r["generator_model"] = "gpt"

    def dropped_source(e):
        s = e["dataset"][0]["source_id"]
        e["dataset"] = [r for r in e["dataset"] if r["source_id"] != s]

    def reported_cell(e):
        e["reported"]["cell_counts"]["cohort_unanswerable"]["cells_with_one_row"] = 733

    def reported_frr(e):
        e["reported"]["frr_mrr"]["qwen|full_1600_run0"]["frr"]["count"] += 1

    def reported_joint(e):
        e["reported"]["joint_margin"]["joint_probability"]["all_gaps_0"] = 0.80

    def invalid_relabel(e):
        s = next(s for s in e["c0_s"] if s["predicted"] in CODES)
        s["judge_text"] = re.sub(r"CLASSIFICATION:[^\n]*", "CLASSIFICATION: REFUSE_MADE_UP", s["judge_text"], 1)
        s["predicted"] = "REFUSE_MADE_UP"

    return {"reorder first-judge rows (cohort run 0)": c(reorder),
            "score change in a second-judge row (5 to 2)": c(score_change),
            "membership change: drop one second-judge row (run 1)": c(membership),
            "label flip in a second-judge row (answer_attempt to a refusal code)": c(label_flip),
            "generator label swap on one cohort row": c(generator_swap),
            "dropped source in the dataset": c(dropped_source),
            "reported cohort single-row cell count set to 733": c(reported_cell),
            "reported FRR count plus 1": c(reported_frr),
            "reported joint probability at 0 set to 0.80": c(reported_joint),
            "second-judge label replaced by an invalid code": c(invalid_relabel)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    d = load()
    chk0 = Checks()
    chk0.add("dataset sha256 equals the pinned release", sha(DATA) == DATA_SHA)
    chk, out = run(d, np.random.default_rng(STREAM))
    chk.items = chk0.items + chk.items
    tests = []
    for name, e in corruptions(d).items():
        try:
            c2, _ = run(e, None)
            failed = c2.failed()
        except Exception as ex:  # a crash on corrupt input also counts as a rejection
            failed = [f"exception: {type(ex).__name__}: {ex}"]
        tests.append({"corruption": name, "rejected": bool(failed), "failed_checks": failed[:6]})
    rec = {"label": "second implementation, fix round 2 zero-compute results",
           "validator": "validate/validate_fix2.py", "reported": REPORTED,
           "inputs": {k: v for k, v in FILES.items()} | {"dataset": DATA, "sealed": SEALED},
           "input_sha256": {k: sha(os.path.join(PKG, v)) for k, v in FILES.items()} | {
               "reported": sha(os.path.join(PKG, REPORTED))},
           "resampling_stream": STREAM, "n_resamples": B, "lstsq_fallbacks": LSTSQ_FALLBACKS[0],
           "tolerances": {"counts_and_means": "exact (1e-9)", "interval_bounds": BOUND_TOL, "se": "10%",
                          "critical_value": 0.15, "joint_probability": JOINT_TOL},
           "n_checks": len(chk.items), "n_failed": len(chk.failed()), "failed": chk.failed(),
           "checks": chk.items, "recomputed": out, "corruption_tests": tests,
           "not_covered": "the AMENDMENT-3 Llama analysis (no Llama reply existed when this ran); the judges' "
                          "verdicts against human labels",
           "passed": not chk.failed() and all(t["rejected"] for t in tests)}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"n_checks": rec["n_checks"], "failed": rec["failed"],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests),
                      "passed": rec["passed"]}, indent=1))


if __name__ == "__main__":
    main()
