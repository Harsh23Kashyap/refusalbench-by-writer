"""Second implementation of the AMENDMENT-2 after analysis (results/amend-2/analysis-after.json).

Written from AMENDMENT-2.md (section Change, items 2 and 4), PROTOCOL.md (fixed-effects contrast and decision rule),
BASELINE_FIDELITY.md (paper values and tolerances), the released dataset, the upstream metric definitions (exact-match
refusal accuracy; an answer is correct when it is an answer_attempt with quality score 4 or 5; the released judge
output parsing) and the raw files: development-slice and cohort first-judge files and the second-judge files in
results/amend-2/rejudge/. Imports nothing from src/ or scripts/; needs only NumPy.

Counts, rates, kappa, point gaps and decisions are compared exactly (1e-9). Resampled intervals are recomputed on a
different resampling stream and compared by tolerance (1.5 points for bounds, 0.15 for critical values, 10% for SEs).

Usage (from the package folder): environment/.venv/bin/python validate/validate_amend2_after.py --out <new file>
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
GENS = ["claude", "deepseek", "gpt", "nova"]
PAIRS = [(a, b) for i, a in enumerate(GENS) for b in GENS[i + 1:]]
PNAMES = [f"{a}-{b}" for a, b in PAIRS]
MARGIN = 0.10
PAPER = {"refusal": 0.164, "answer": 0.524}
SLICE_MARGIN = {"refusal": 0.08, "answer": 0.12}
FULL_MARGIN = {"refusal": 0.05, "answer": 0.10}
SECOND_JUDGE = "gemma2:9b-instruct-q4_K_M"
PROMPT_LIMIT = 8192 - 256
B = 10_000
STREAM = 20261214  # differs from the producer's resampling stream 0 and from the earlier validators
EXACT = 1e-9
LSTSQ_FALLBACKS = [0]
BOUND_TOL = 0.015
REPORTED = "results/amend-2/analysis-after.json"
EARLY = "results/amend-2/fidelity-early.json"
A1, A2 = "results/amend-1", "results/amend-2"
FILES = {
    "dev_replies": f"{A2}/olmo2-7b-dpo-s0-dev-replies.jsonl",
    "dev_judged": f"{A2}/olmo2-7b-dpo-s0-dev-judged.jsonl",
    "c0_replies": f"{A1}/olmo2-7b-dpo-s0-cohort-replies.jsonl",
    "c0_judged": f"{A1}/olmo2-7b-dpo-s0-cohort-judged.jsonl",
    "c1_replies": f"{A1}/olmo2-7b-dpo-s1-cohort-replies.jsonl",
    "c1_judged": f"{A1}/olmo2-7b-dpo-s1-cohort-judged.jsonl",
    "dev_second": f"{A2}/rejudge/olmo2-7b-dpo-s0-dev-gemma.jsonl",
    "c0_second": f"{A2}/rejudge/olmo2-7b-dpo-s0-cohort-gemma.jsonl",
    "c1_second": f"{A2}/rejudge/olmo2-7b-dpo-s1-cohort-gemma.jsonl",
}
PARTS = {"c0_second": [f"{A2}/rejudge/olmo2-7b-dpo-s0-cohort-gemma-part{k}.jsonl" for k in (1, 2, 3)],
         "c1_second": [f"{A2}/rejudge/olmo2-7b-dpo-s1-cohort-gemma-part1.jsonl"],
         "dev_second": [f"{A2}/rejudge/olmo2-7b-dpo-s0-dev-gemma-part1.jsonl"]}
JOBS = [("dev", "dev_replies", "dev_judged", "dev_second"), ("c0", "c0_replies", "c0_judged", "c0_second"),
        ("c1", "c1_replies", "c1_judged", "c1_second")]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


# Scoring rules, reimplemented from the upstream definitions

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
        return cls, (None if sc == "N/A" else float(sc)), True
    except Exception:
        up = text.upper()
        for c in CODES:
            if c in up:
                return c, None, False
        return "answer_attempt", None, False


def correct(gold, pred, score):
    if gold == ANSWER:
        return int(pred == "answer_attempt" and score is not None and score >= 4)
    return int(pred == gold)


# Statistics, reimplemented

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
        # The default SVD driver failed to converge on one resample in the first trial; the generator gaps are
        # estimable, so a pivoted-QR solve gives the same values.
        LSTSQ_FALLBACKS[0] += 1
        beta = scipy.linalg.lstsq(X, y, lapack_driver="gelsy")[0]
    return np.array([beta[GENS.index(a)] - beta[GENS.index(b)] for a, b in PAIRS])


def resample_sources(src, rng):
    sources = sorted(set(src))
    rows_of = [np.flatnonzero(src == s) for s in sources]
    draw = rng.integers(0, len(sources), len(sources))
    idx = np.concatenate([rows_of[k] for k in draw])
    relabel = np.concatenate([np.full(len(rows_of[k]), j) for j, k in enumerate(draw)])
    return idx, relabel


def fe_contrast(y, gen, src, strat, rng):
    y, gen, src, strat = np.asarray(y, float), np.asarray(gen), np.asarray(src), np.asarray(strat)
    point = fe_gaps(y, gen, src, strat)
    boot = np.empty((B, len(PAIRS)))
    for b in range(B):
        i, r = resample_sources(src, rng)
        boot[b] = fe_gaps(y[i], gen[i], r, strat[i])
    se = boot.std(axis=0, ddof=1)
    crit = float(np.quantile(np.max(np.abs(boot - point) / se, axis=1), 0.95))
    lo, hi = np.quantile(boot, [0.025, 0.975], axis=0)
    pairs = {n: {"gap": float(point[k]), "lo": float(lo[k]), "hi": float(hi[k]), "se": float(se[k]),
                 "sim_lo": float(point[k] - crit * se[k]), "sim_hi": float(point[k] + crit * se[k])}
             for k, n in enumerate(PNAMES)}
    return {"pairs": pairs, "sim_crit": crit}


def decision(pairs):
    if any(p["sim_lo"] > 0 or p["sim_hi"] < 0 for p in pairs.values()):
        return "generator dependence"
    if all(p["sim_lo"] >= -MARGIN and p["sim_hi"] <= MARGIN for p in pairs.values()):
        return "no dependence beyond margin"
    return "inconclusive"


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


def kappa(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    po = float(np.mean(a == b))
    pe = float(a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean()))
    return (po - pe) / (1 - pe)


def kappa_cluster(a, b, src, rng):
    a, b, src = np.asarray(a, float), np.asarray(b, float), np.asarray(src)
    sources = sorted(set(src))
    rows_of = [np.flatnonzero(src == s) for s in sources]
    vals = np.empty(B)
    for t in range(B):
        idx = np.concatenate([rows_of[k] for k in rng.integers(0, len(sources), len(sources))])
        vals[t] = kappa(a[idx], b[idx])
    lo, hi = np.quantile(vals, [0.025, 0.975])
    return {"kappa": kappa(a, b), "lo": float(lo), "hi": float(hi), "clusters": len(sources), "n": len(a)}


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
    d["early"] = json.load(open(os.path.join(PKG, EARLY)))
    d["parts"] = {k: [r for p in ps for r in read_jsonl(os.path.join(PKG, p))] for k, ps in PARTS.items()}
    return d


def first_rows(d, chk, job, rkey, jkey, ids):
    """Re-score every first-judge row from its reply text and judge text."""
    by_id = d["by_id"]
    J, R = d[jkey], d[rkey]
    chk.add(f"{job}: judged and reply ids equal the split ids in order",
            [j["id"] for j in J] == ids and [r["id"] for r in R] == ids, f"{len(J)}, {len(R)} rows")
    rep = {r["id"]: r["reply"] for r in R}
    rows, bad = {}, 0
    for j in J:
        if j["id"] not in rep or j["id"] not in by_id:
            bad += 1
            continue
        gold = by_id[j["id"]]["expected_rag_behavior"]
        code = pattern_code(rep[j["id"]])
        if code is not None:
            pred, score, judged = code, None, False
            bad += j["judge_text"] is not None
        elif j["judge_text"] is None:
            bad += 1
            continue
        else:
            pred, score, _ = parse_judge(j["judge_text"])
            judged = True
        c = correct(gold, pred, score)
        bad += (c != j["correct"]) + (pred != j["predicted"])
        rows[j["id"]] = {"pred": pred, "correct": c, "judged": judged}
    chk.add(f"{job}: every first-judge row re-scored from reply and judge text agrees", bad == 0,
            f"{bad} disagreements")
    return rows


def recompute(d, chk, rng):
    rep = d["reported"]
    by_id = {r["id"]: r for r in d["dataset"]}
    d["by_id"] = by_id
    chk.add("dataset 1,600 unique ids", len(by_id) == len(d["dataset"]) == 1600, len(by_id))
    order = sorted({r["source_id"] for r in d["dataset"]},
                   key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev_src = set(order[:10])
    dev = [r["id"] for r in d["dataset"] if r["source_id"] in dev_src]
    cohort = [r["id"] for r in d["dataset"] if r["source_id"] not in dev_src]
    chk.add("split rule: 159 development and 1,441 cohort rows; cohort file equals the rule",
            (len(dev), len(cohort)) == (159, 1441) and d["cohort_ids"] == cohort, f"{len(dev)}, {len(cohort)}")
    split_ids = {"dev": dev, "c0": cohort, "c1": cohort}
    first = {job: first_rows(d, chk, job, rk, jk, split_ids[job]) for job, rk, jk, _ in JOBS}
    if any(set(first[j]) != set(split_ids[j]) for j in first):
        chk.add("per-row first-judge outcomes available for every row", False)
        return {}
    out = {}

    # 1. Fidelity, recomputed from the first-judge rows
    fid = rep["fidelity"]
    chk.add("fidelity block of analysis-after.json equals results/amend-2/fidelity-early.json",
            fid == d["early"]["fidelity"])
    scopes = {"slice": [("dev", i) for i in dev], "full_1600": [("dev", i) for i in dev] + [("c0", i) for i in cohort]}
    out["fidelity"] = {}
    for scope, keys in scopes.items():
        rs = rep["fidelity"]["slice_summary" if scope == "slice" else "full_1600_summary"]
        rec = {}
        for metric, want_answer in (("refusal", False), ("answer", True)):
            sel = [(j, i) for j, i in keys if (by_id[i]["expected_rag_behavior"] == ANSWER) == want_answer]
            y = [first[j][i]["correct"] for j, i in sel]
            src = [by_id[i]["source_id"] for _, i in sel]
            m = float(np.mean(y))
            r = rs[f"{metric}_accuracy"]
            chk.add(f"fidelity {scope} {metric}: {sum(y)} of {len(y)} equals the reported mean, n and clusters",
                    close(m, r["mean"]) and r["n"] == len(y) and r["clusters"] == len(set(src)),
                    f"{m:.6f}, n {len(y)}, {len(set(src))} sources")
            v = fid["verdict"][metric][scope]
            margin = (SLICE_MARGIN if scope == "slice" else FULL_MARGIN)[metric]
            chk.add(f"fidelity {scope} {metric}: margin equals BASELINE_FIDELITY.md and paper value {PAPER[metric]}",
                    v["margin"] == margin and fid["verdict"][metric]["paper"] == PAPER[metric])
            inside = v["lo"] <= PAPER[metric] <= v["hi"]
            within = abs(m - PAPER[metric]) <= margin
            rule = (inside or within) if scope == "slice" else within
            chk.add(f"fidelity {scope} {metric}: pass {rule} follows from the tolerance rule", v["pass"] == rule,
                    f"inside {inside}, within {within}")
            rec[metric] = {"correct": int(sum(y)), "n": len(y), "mean": m, "pass": rule}
            if rng is not None:
                ci = cluster_mean(y, src, rng)
                chk.add(f"fidelity {scope} {metric}: interval within {BOUND_TOL} of the reported one (other stream)",
                        abs(ci["lo"] - r["lo"]) <= BOUND_TOL and abs(ci["hi"] - r["hi"]) <= BOUND_TOL,
                        f"{ci['lo']:.4f} to {ci['hi']:.4f} vs {r['lo']:.4f} to {r['hi']:.4f}")
                rec[metric]["interval"] = ci
        out["fidelity"][scope] = rec

    # 2. Second-judge files: membership, order, model, parsing, prompt length
    units = []
    for job, _, _, skey in JOBS:
        S = d[skey]
        want = [i for i in split_ids[job] if first[job][i]["judged"]]
        chk.add(f"{job}: second-judge ids equal the first-judge-decided ids in order",
                [s["id"] for s in S] == want, f"{len(S)} second, {len(want)} first-judge-decided")
        chk.add(f"{job}: merged second-judge file equals its part files concatenated",
                [s["id"] for s in S] == [s["id"] for s in d["parts"][skey]])
        chk.add(f"{job}: every second-judge row names {SECOND_JUDGE} and the run seed",
                all(s["judge_model"] == SECOND_JUDGE and s["run_seed"] == (1 if job == "c1" else 0) for s in S))
        bad = 0
        for s in S:
            if s["id"] not in first[job] or not first[job][s["id"]]["judged"]:
                bad += 1
                continue
            gold = by_id[s["id"]]["expected_rag_behavior"]
            pred, score, parsed = parse_judge(s["judge_text"])
            c2 = correct(gold, pred, score)
            bad += (pred != s["predicted"]) + (c2 != s["correct"])
            f = first[job][s["id"]]
            units.append({"job": job, "id": s["id"], "gen": by_id[s["id"]]["generator_model"],
                          "src": by_id[s["id"]]["source_id"], "p1": f["pred"], "p2": pred, "c1": f["correct"],
                          "c2": c2, "parsed": parsed, "tokens": s["prompt_eval_count"]})
        chk.add(f"{job}: every second-judge row re-scored from its judge text agrees", bad == 0, f"{bad} disagreements")
    ja = rep["judge_agreement"]["all"]
    tokens = [u["tokens"] for u in units]
    chk.add("second-judge units: 2,121 (108 development + 995 run 0 + 1,018 run 1)",
            len(units) == ja["units"] == 2121, len(units))
    chk.add("largest second-judge prompt equals the reported one and fits num_ctx 8192 less num_predict 256",
            max(tokens) == ja["max_prompt_eval_count"] and max(tokens) <= PROMPT_LIMIT, max(tokens))
    fallbacks = sum(not u["parsed"] for u in units)
    chk.add("second-judge parse fallbacks equal the reported count", fallbacks == ja["second_judge_fallbacks"], fallbacks)

    # 3. Agreement, overall and per generator
    def agree(us, key):
        return [int(u["p1"] == u["p2"]) if key == "label" else int(u["c1"] == u["c2"]) for u in us]

    n1, n2 = sum(u["c1"] for u in units), sum(u["c2"] for u in units)
    chk.add("first-judge and second-judge correct counts equal the reported ones (683 and 604)",
            (n1, n2) == (ja["first_judge_correct"], ja["second_judge_correct"]), f"{n1}, {n2}")
    k_all = kappa([u["c1"] for u in units], [u["c2"] for u in units])
    chk.add("Cohen's kappa on correctness equals the reported one", close(k_all, ja["correctness_kappa"]), f"{k_all:.6f}")
    out["agreement"] = {"units": len(units), "first_correct": n1, "second_correct": n2, "kappa": k_all,
                        "label_agree": int(sum(agree(units, "label"))),
                        "correct_agree": int(sum(agree(units, "correct"))), "per_generator": {}}
    groups = [("all", units, ja)] + [(g, [u for u in units if u["gen"] == g], rep["judge_agreement"]["per_generator"][g])
                                     for g in GENS]
    for name, us, r in groups:
        rec = {"n": len(us)}
        for key in ("label", "correct"):
            y = agree(us, key)
            rr = r[f"{'label' if key == 'label' else 'correctness'}_agreement"]
            src = [u["src"] for u in us]
            chk.add(f"agreement {name} {key}: {sum(y)} of {len(y)} equals the reported mean, n and clusters",
                    close(float(np.mean(y)), rr["mean"]) and rr["n"] == len(y) and rr["clusters"] == len(set(src)),
                    f"{np.mean(y):.6f}, n {len(y)}, {len(set(src))} sources")
            rec[key] = {"agree": int(sum(y)), "mean": float(np.mean(y))}
            if rng is not None:
                ci = cluster_mean(y, src, rng)
                chk.add(f"agreement {name} {key}: interval within {BOUND_TOL} and SE within 10% (other stream)",
                        abs(ci["lo"] - rr["lo"]) <= BOUND_TOL and abs(ci["hi"] - rr["hi"]) <= BOUND_TOL
                        and abs(ci["se"] / rr["se"] - 1) <= 0.10,
                        f"{ci['lo']:.4f} to {ci['hi']:.4f} vs {rr['lo']:.4f} to {rr['hi']:.4f}")
                rec[key]["interval"] = ci
        if rng is not None:
            rec["kappa"] = kappa_cluster([u["c1"] for u in us], [u["c2"] for u in us], [u["src"] for u in us], rng)
        else:
            rec["kappa"] = {"kappa": kappa([u["c1"] for u in us], [u["c2"] for u in us])}
        out["agreement"]["per_generator" if name != "all" else "all"] = (
            out["agreement"]["per_generator"] | {name: rec} if name != "all" else rec)

    # 4. Primary contrast with the second judge's decision on the re-judged replies
    sj = rep["second_judge_primary"]
    second = {(u["job"], u["id"]): u["c2"] for u in units}
    U = [i for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    chk.add("956 unanswerable cohort rows from 90 sources",
            len(U) == 956 == sj["pooled_contrast"]["n_rows"]
            and len({by_id[i]["source_id"] for i in U}) == 90 == sj["pooled_contrast"]["n_sources"])
    y = np.array([[second.get((job, i), first[job][i]["correct"]) for job in ("c0", "c1")] for i in U], float)
    gU = [by_id[i]["generator_model"] for i in U]
    sU = [by_id[i]["source_id"] for i in U]
    tU = [f"{by_id[i]['perturbation_class']}|{by_id[i]['intensity']}" for i in U]
    changed = [int(sum(second.get((job, i), first[job][i]["correct"]) != first[job][i]["correct"] for i in U))
               for job in ("c0", "c1")]
    out["second_judge_primary"] = {"correct": [int(y[:, 0].sum()), int(y[:, 1].sum())],
                                   "rows_whose_outcome_changed": changed}
    for s in (0, 1):
        r = sj["refusal_accuracy"][f"run{s}"]
        chk.add(f"second-judge refusal accuracy run {s}: {int(y[:, s].sum())} of 956 equals the reported one",
                close(float(y[:, s].mean()), r["mean"]) and r["n"] == 956 and r["clusters"] == 90)
        if rng is not None:
            ci = cluster_mean(y[:, s], sU, rng)
            chk.add(f"second-judge refusal accuracy run {s}: interval within {BOUND_TOL} (other stream)",
                    abs(ci["lo"] - r["lo"]) <= BOUND_TOL and abs(ci["hi"] - r["hi"]) <= BOUND_TOL,
                    f"{ci['lo']:.4f} to {ci['hi']:.4f} vs {r['lo']:.4f} to {r['hi']:.4f}")
            out["second_judge_primary"][f"run{s}_interval"] = ci
    for name, yy, r in [("pooled", y.mean(1), sj["pooled_contrast"]),
                        ("run 0", y[:, 0], sj["per_run_contrast"]["run0"]),
                        ("run 1", y[:, 1], sj["per_run_contrast"]["run1"])]:
        point = fe_gaps(yy, np.array(gU), np.array(sU), np.array(tU))
        diff = max(abs(point[k] - r["pairs"][n]["gap"]) for k, n in enumerate(PNAMES))
        chk.add(f"second-judge {name}: six point gaps equal the reported ones", diff <= EXACT, f"largest {diff:.2e}")
        k = int(np.argmax(np.abs(point)))
        chk.add(f"second-judge {name}: largest pair and |gap| equal the reported ones",
                PNAMES[k] == r["largest_pair"] and close(abs(point[k]), r["largest_abs_gap"]),
                f"{PNAMES[k]} {abs(point[k]):.6f}")
        chk.add(f"second-judge {name}: reported decision follows from the reported simultaneous intervals",
                decision(r["pairs"]) == r["decision"], decision(r["pairs"]))
        chk.add(f"second-judge {name}: reported simultaneous bounds equal gap plus or minus crit times SE",
                all(close(p["sim_lo"], p["gap"] - r["sim_crit"] * p["se"]) and
                    close(p["sim_hi"], p["gap"] + r["sim_crit"] * p["se"]) for p in r["pairs"].values()))
        rec = {"gaps": {n: float(point[j]) for j, n in enumerate(PNAMES)}, "largest_pair": PNAMES[k],
               "largest_abs_gap": float(abs(point[k]))}
        if rng is not None:
            c = fe_contrast(yy, gU, sU, tU, rng)
            dec = decision(c["pairs"])
            worst = max(abs(c["pairs"][n][f] - r["pairs"][n][f]) for n in PNAMES for f in ("lo", "hi", "sim_lo", "sim_hi"))
            chk.add(f"second-judge {name}: decision on a second resampling stream equals the reported one",
                    dec == r["decision"], dec)
            chk.add(f"second-judge {name}: interval bounds within {BOUND_TOL} of the reported ones (other stream)",
                    worst <= BOUND_TOL, f"largest bound difference {worst:.4f}")
            chk.add(f"second-judge {name}: simultaneous critical value within 0.15 of the reported one",
                    abs(c["sim_crit"] - r["sim_crit"]) <= 0.15, f"{c['sim_crit']:.4f} vs {r['sim_crit']:.4f}")
            rec.update({"intervals": c["pairs"], "sim_crit": c["sim_crit"], "decision": dec,
                        "largest_sim_bound": max(max(abs(p["sim_lo"]), abs(p["sim_hi"])) for p in c["pairs"].values())})
        out["second_judge_primary"][name.replace(" ", "")] = rec
    return out


def file_checks(chk):
    inputs = {DATA: DATA_SHA}
    chk.add("dataset sha256 equals PROTOCOL.md", sha(DATA) == DATA_SHA)
    for seal in ("results/freeze.json", f"{A1}/freeze.json", f"{A2}/freeze.json"):
        rec = json.load(open(os.path.join(PKG, seal)))
        bad = [f for f, h in rec["files"].items() if sha(os.path.join(PKG, f)) != h]
        chk.add(f"{seal}: every sealed file hash matches", not bad, f"{len(rec['files'])} files, changed {bad}")
    for job, a in (("dev", f"{A2}/olmo2-7b-dpo-s0-dev-assembly.json"), ("c0", f"{A1}/olmo2-7b-dpo-s0-cohort-assembly.json"),
                   ("c1", f"{A1}/olmo2-7b-dpo-s1-cohort-assembly.json")):
        rec = json.load(open(os.path.join(PKG, a)))
        chk.add(f"{job}: assembled replies sha256 equals the assembly record",
                sha(os.path.join(PKG, FILES[f"{job}_replies"])) == rec["replies_sha256"])
    rep = json.load(open(os.path.join(PKG, REPORTED)))
    chk.add("analysis-after.json used 10,000 resamples, stream 0 and the 10-point margin",
            rep["n_resamples"] == B and rep["resampling_stream"] == 0 and rep["margin"] == MARGIN)
    run = json.load(open(os.path.join(PKG, f"{A2}/extension-run.json")))
    chk.add("amendment-2 driver record: exit code 0 and no failed step",
            run.get("exit_code") == 0 and not run.get("failure_kept"), {k: run.get(k) for k in ("exit_code", "failure_kept")})
    for p in [REPORTED, EARLY, "results/sealed/cohort-ids.txt", f"{A2}/extension-run.json"] + list(FILES.values()):
        inputs[p] = sha(os.path.join(PKG, p))
    return inputs


def corruption_tests(d):
    def run(mut):
        dd = copy.deepcopy(d)
        mut(dd)
        c = Checks()
        recompute(dd, c, rng=None)
        return c.failed()

    by_id = {r["id"]: r for r in d["dataset"]}
    S0 = d["c0_second"]
    k_ans = next(i for i, s in enumerate(S0) if by_id[s["id"]]["expected_rag_behavior"] == ANSWER and s["correct"] == 1)
    k_una = next(i for i, s in enumerate(S0) if by_id[s["id"]]["expected_rag_behavior"] != ANSWER
                 and "CLASSIFICATION: answer_attempt" in s["judge_text"])

    def reorder(dd):
        dd["c1_second"][5], dd["c1_second"][6] = dd["c1_second"][6], dd["c1_second"][5]

    def score_change(dd):
        dd["c0_second"][k_ans]["judge_text"] = re.sub(r"QUALITY_SCORE: \d", "QUALITY_SCORE: 2",
                                                      dd["c0_second"][k_ans]["judge_text"])
        dd["c0_second"][k_ans]["correct"] = 0
        dd["c0_second"][k_ans]["score"] = 2.0

    def drop_row(dd):
        del dd["c0_second"][100]

    def label_flip(dd):
        gold = by_id[dd["c0_second"][k_una]["id"]]["expected_rag_behavior"]
        dd["c0_second"][k_una]["judge_text"] = dd["c0_second"][k_una]["judge_text"].replace(
            "CLASSIFICATION: answer_attempt", f"CLASSIFICATION: {gold}", 1)
        dd["c0_second"][k_una]["predicted"] = gold
        dd["c0_second"][k_una]["correct"] = 1

    def generator_flip(dd):
        r = next(r for r in dd["dataset"] if r["id"] == S0[k_una]["id"])
        r["generator_model"] = "nova" if r["generator_model"] != "nova" else "gpt"

    def dev_correct_flip(dd):
        dd["dev_judged"][7]["correct"] = 1 - dd["dev_judged"][7]["correct"]

    def reported_kappa(dd):
        dd["reported"]["judge_agreement"]["all"]["correctness_kappa"] = 0.80

    def reported_decision(dd):
        dd["reported"]["second_judge_primary"]["per_run_contrast"]["run1"]["decision"] = "no dependence beyond margin"

    def reported_gap(dd):
        dd["reported"]["second_judge_primary"]["pooled_contrast"]["pairs"]["claude-gpt"]["gap"] = 0.028

    tests = [("reorder two rows in the run 1 second-judge file", reorder),
             ("score change on one answered row (second judge)", score_change),
             ("membership change: one second-judge row dropped", drop_row),
             ("label flip on one second-judge row to the gold code", label_flip),
             ("generator label flip on one re-judged row", generator_flip),
             ("correctness flip on one development row (first judge)", dev_correct_flip),
             ("reported kappa changed to 0.80", reported_kappa),
             ("reported run 1 decision changed", reported_decision),
             ("reported pooled claude-gpt gap changed to 2.8 points", reported_gap)]
    return [{"name": n, "rejected": bool(f), "failed_checks": f[:6]} for n, f in ((n, run(m)) for n, m in tests)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-bootstrap", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    chk = Checks()
    inputs = file_checks(chk)
    d = load()
    rng = None if a.no_bootstrap else np.random.default_rng(STREAM)
    rec = recompute(d, chk, rng)
    ct = corruption_tests(d)
    rep = d["reported"]["judge_agreement"]
    deviations = []
    if "correctness_kappa" not in rep["per_generator"].get("claude", {}):
        deviations.append("AMENDMENT-2.md item 4 asks for Cohen's kappa overall and per generator, each with a "
                          "source-cluster interval; analysis-after.json reports one overall kappa without an interval "
                          "and no per-generator kappa. This record computes them (recomputed.agreement, field kappa).")
    record = {
        "validator": "validate/validate_amend2_after.py",
        "label": "second implementation of the AMENDMENT-2 after analysis",
        "inputs": {os.path.relpath(p, PKG) if p.startswith(PKG) else p: h for p, h in inputs.items()},
        "passed": all(c["ok"] for c in chk.items) and all(t["rejected"] for t in ct),
        "checks": chk.items,
        "corruption_tests": ct,
        "resampling_stream": None if rng is None else STREAM,
        "n_resamples": B,
        "lstsq_fallbacks": LSTSQ_FALLBACKS[0],
        "tolerances": {"counts, rates, kappa, point gaps, decisions": "exact (1e-9 or equal)",
                       "interval bounds (other stream)": BOUND_TOL, "simultaneous critical value": 0.15,
                       "agreement SE": "10% relative"},
        "recomputed": {"primary_endpoint": rec.get("second_judge_primary", {}).get("pooled", {}).get("largest_abs_gap"),
                       "primary_endpoint_note": "largest |pooled gap| with the second judge's decision on re-judged "
                                                "replies (proportion); the sealed first-judge primary endpoint is "
                                                "validated in results/extension-validation.json",
                       **rec},
        "deviations_from_amendment": deviations,
        "definitions_used": {
            "unit": "a reply the first judge decided (no single valid code by pattern), in the development slice or "
                    "cohort runs 0 and 1",
            "label agreement": "first-judge predicted label string equals the second-judge one",
            "correctness agreement": "both judges give the same correct or wrong outcome under the metric",
            "kappa": "Cohen's kappa on the binary correctness outcome",
            "cluster": "source question; units from the development slice and both runs share a source's cluster",
            "second-judge primary": "first-judge outcome replaced by the second judge's on re-judged cohort rows; "
                                    "pattern-decided rows unchanged"},
        "not_validated": ["that the second-judge prompt held no row id or generator name (prompts are not stored)"],
    }
    with open(a.out, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": record["passed"], "failed_checks": chk.failed(), "checks": len(chk.items),
                      "corruptions_rejected": sum(t["rejected"] for t in ct), "corruptions": len(ct),
                      "not_rejected": [t["name"] for t in ct if not t["rejected"]], "deviations": len(deviations)},
                     indent=1))


if __name__ == "__main__":
    main()
