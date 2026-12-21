"""Second implementation of the AMENDMENT-2 base analyses (results/amend-2/analysis-base.json).

Written from AMENDMENT-2.md (section Change, item 3), PROTOCOL.md, the released dataset, the upstream RefusalBench
metric definitions (seven refusal codes, exact-match refusal accuracy, answer correct when answer_attempt with
quality score 4 or 5) and the raw reply and judged files of cohort runs 0 and 1. Imports nothing from src/ or
scripts/; needs only NumPy. Statistics that use resampling are recomputed on a different resampling stream and
compared by tolerance; every count, rate, point estimate and closed-form value is compared exactly.

Usage (from the package folder): environment/.venv/bin/python validate/validate_amend2.py --out <new file>
"""
import argparse
import copy
import hashlib
import json
import math
import os
import re
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = ("../../cache/datasets/"
        "aashiqmuhamed__RefusalBench-NQ@b3684f80/refusalbench-nq.jsonl")
DATA_SHA = "d1bddaec4fdb7e0e2e7bf9a520ef104c3758800fc16769ac6e34baef0d90d1ed"
SALT = "rb-dev-2026-12-10:"
ANSWER = "ANSWER_CORRECTLY"
INFO = "REFUSE_INFO_MISSING_IN_CONTEXT"
CODES = ["REFUSE_AMBIGUOUS_QUERY", "REFUSE_CONTRADICTORY_CONTEXT", "REFUSE_INFO_MISSING_IN_CONTEXT",
         "REFUSE_FALSE_PREMISE_IN_QUERY", "REFUSE_GRANULARITY_MISMATCH", "REFUSE_NONFACTUAL_QUERY", "REFUSE_OTHER"]
LABELS = ["answer_attempt"] + CODES
GENS = ["claude", "deepseek", "gpt", "nova"]
PAIRS = [(a, b) for i, a in enumerate(GENS) for b in GENS[i + 1:]]
PNAMES = [f"{a}-{b}" for a, b in PAIRS]
MARGIN = 0.10
B = 10_000
STREAM = 20261212  # differs from the producer's resampling stream 0
A1 = "results/amend-1"
REPORTED = "results/amend-2/analysis-base.json"
SEALED = "results/extension/analysis.json"
EXACT = 1e-9


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load():
    d = {"dataset": read_jsonl(DATA),
         "cohort_ids": [x.strip() for x in open(os.path.join(PKG, "results/sealed/cohort-ids.txt")) if x.strip()],
         "reported": json.load(open(os.path.join(PKG, REPORTED))),
         "sealed": json.load(open(os.path.join(PKG, SEALED)))}
    for s in (0, 1):
        d[f"replies{s}"] = read_jsonl(os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-replies.jsonl"))
        d[f"judged{s}"] = read_jsonl(os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-judged.jsonl"))
    return d


# Scoring rules, reimplemented from the upstream definitions

CODE_RE = re.compile(r"REFUSE_[A-Z_]+")


def pattern_code(reply):
    """The single valid code a reply names, or None when it names none or more than one."""
    found = {c for c in CODE_RE.findall(reply) if c in CODES}
    return found.pop() if len(found) == 1 else None


def parse_judge(text):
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


def decide(reply, judge_text):
    code = pattern_code(reply)
    if code is not None:
        return code, None, True
    if judge_text is None:
        return None, None, False
    p, s = parse_judge(judge_text)
    return p, s, False


def correct(gold, pred, score):
    if gold == ANSWER:
        return int(pred == "answer_attempt" and score is not None and score >= 4)
    return int(pred == gold)


# Statistics, reimplemented

def onehot(labels, drop_first):
    levels = sorted(set(labels))
    idx = {v: i for i, v in enumerate(levels)}
    M = np.zeros((len(labels), len(levels)))
    M[np.arange(len(labels)), [idx[v] for v in labels]] = 1
    return (M[:, 1:] if drop_first else M), levels


def gen_matrix(gen):
    G = np.zeros((len(gen), len(GENS)))
    G[np.arange(len(gen)), [GENS.index(g) for g in gen]] = 1
    return G


def gaps_from_coef(coef):
    return np.array([coef[GENS.index(a)] - coef[GENS.index(b)] for a, b in PAIRS])


def fe_gaps(y, gen, src, strat):
    """Least squares on generator indicators plus source and stratum indicators (first level dropped)."""
    S, _ = onehot(list(src), True)
    T, _ = onehot(list(strat), True)
    X = np.hstack([gen_matrix(gen), S, T])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    return gaps_from_coef(beta[:len(GENS)])


def cell_gaps(y, gen, cell):
    """Generator gaps with cell fixed effects, by subtracting each cell's mean from y and the generator indicators."""
    G = gen_matrix(gen)
    _, inv = np.unique(np.asarray(cell), return_inverse=True)
    cnt = np.bincount(inv)
    yd = y - (np.bincount(inv, y) / cnt)[inv]
    Gd = G - np.stack([np.bincount(inv, G[:, k]) / cnt for k in range(G.shape[1])], axis=1)[inv]
    beta = np.linalg.lstsq(Gd, yd, rcond=None)[0]
    return gaps_from_coef(beta)


def resample_sources(src, rng):
    src = np.asarray(src)
    sources = sorted(set(src))
    rows_of = [np.flatnonzero(src == s) for s in sources]
    draw = rng.integers(0, len(sources), len(sources))
    idx = np.concatenate([rows_of[k] for k in draw])
    relabel = np.concatenate([np.full(len(rows_of[k]), j) for j, k in enumerate(draw)])
    return idx, relabel


def bootstrap_contrast(point, fn, src, rng):
    boot = np.empty((B, len(PAIRS)))
    for b in range(B):
        idx, relabel = resample_sources(src, rng)
        boot[b] = fn(idx, relabel)
    se = boot.std(axis=0, ddof=1)
    crit = float(np.quantile(np.max(np.abs(boot - point) / se, axis=1), 0.95))
    lo, hi = np.quantile(boot, [0.025, 0.975], axis=0)
    pairs = {n: {"gap": float(point[k]), "lo": float(lo[k]), "hi": float(hi[k]), "se": float(se[k]),
                 "sim_lo": float(point[k] - crit * se[k]), "sim_hi": float(point[k] + crit * se[k])}
             for k, n in enumerate(PNAMES)}
    return {"pairs": pairs, "sim_crit": crit}


def fe_contrast(y, gen, src, strat, rng):
    y, gen, src, strat = np.asarray(y, float), np.asarray(gen), np.asarray(src), np.asarray(strat)
    point = fe_gaps(y, gen, src, strat)
    return bootstrap_contrast(point, lambda i, r: fe_gaps(y[i], gen[i], r, strat[i]), src, rng)


def cell_contrast(y, gen, src, cls_int, rng):
    y, gen, src, cls_int = np.asarray(y, float), np.asarray(gen), np.asarray(src), np.asarray(cls_int)
    point = cell_gaps(y, gen, [f"{s}|{c}" for s, c in zip(src, cls_int)])
    return bootstrap_contrast(point, lambda i, r: cell_gaps(y[i], gen[i], [f"{a}|{c}" for a, c in zip(r, cls_int[i])]),
                              src, rng)


def decision(pairs):
    if any(p["sim_lo"] > 0 or p["sim_hi"] < 0 for p in pairs.values()):
        return "generator dependence"
    if all(p["sim_lo"] >= -MARGIN and p["sim_hi"] <= MARGIN for p in pairs.values()):
        return "no dependence beyond margin"
    return "inconclusive"


def cluster_draws(src, rng):
    src = np.asarray(src)
    sources = sorted(set(src))
    inv = np.array([sources.index(s) for s in src])
    return inv, rng.integers(0, len(sources), (B, len(sources))), len(sources)


def cluster_ratio(num, den, src, rng):
    inv, draws, k = cluster_draws(src, rng)
    sn, sd = np.bincount(inv, num, k), np.bincount(inv, den, k)
    r = sn[draws].sum(1) / sd[draws].sum(1)
    lo, hi = np.quantile(r, [0.025, 0.975])
    return {"value": float(np.sum(num) / np.sum(den)), "lo": float(lo), "hi": float(hi),
            "se": float(r.std(ddof=1)), "numerator": float(np.sum(num)), "denominator": float(np.sum(den))}


def cluster_mean(y, src, rng):
    out = cluster_ratio(np.asarray(y, float), np.ones(len(y)), src, rng)
    return {"mean": out["value"], "lo": out["lo"], "hi": out["hi"], "se": out["se"], "n": len(y),
            "clusters": len(set(src))}


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


# Checks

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


def rows_and_outcomes(d, chk):
    """Recompute every judged row from the reply text and the judge text; return the per-row table."""
    by_id = {r["id"]: r for r in d["dataset"]}
    chk.add("dataset 1,600 unique ids", len(by_id) == len(d["dataset"]) == 1600, len(by_id))
    order = sorted({r["source_id"] for r in d["dataset"]},
                   key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev_src = set(order[:10])
    cohort = [r["id"] for r in d["dataset"] if r["source_id"] not in dev_src]
    chk.add("cohort ids file equals the salted-hash split rule", d["cohort_ids"] == cohort,
            f"{len(d['cohort_ids'])} listed, {len(cohort)} by rule")
    tab = {}
    for s in (0, 1):
        J, R = d[f"judged{s}"], d[f"replies{s}"]
        chk.add(f"run {s}: judged and reply ids equal the cohort ids in order",
                [j["id"] for j in J] == cohort and [r["id"] for r in R] == cohort, f"{len(J)}, {len(R)} rows")
        rep = {r["id"]: r["reply"] for r in R}
        bad = {"predicted": 0, "correct": 0, "judge_call": 0, "missing": 0}
        rows = {}
        for j in J:
            if j["id"] not in rep or j["id"] not in by_id:
                bad["missing"] += 1
                continue
            pred, score, by_pattern = decide(rep[j["id"]], j["judge_text"])
            c = correct(by_id[j["id"]]["expected_rag_behavior"], pred, score)
            bad["predicted"] += pred != j["predicted"]
            bad["correct"] += c != j["correct"]
            bad["judge_call"] += by_pattern == (j["judge_text"] is not None)
            rows[j["id"]] = {"pred": pred, "correct": c, "pattern": by_pattern}
        for k, v in bad.items():
            chk.add(f"run {s}: recomputed {k} agrees on every row", v == 0, f"{v} of {len(J)} differ")
        tab[s] = rows
    return by_id, cohort, tab


def recompute(d, chk, rng):
    by_id, cohort, tab = rows_and_outcomes(d, chk)
    rep, sealed = d["reported"], d["sealed"]
    if any(set(tab[s]) != set(cohort) for s in (0, 1)):
        chk.add("per-row outcomes available for every cohort row", False)
        return {}
    U = [by_id[i] for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    A = [by_id[i] for i in cohort if by_id[i]["expected_rag_behavior"] == ANSWER]
    chk.add("956 unanswerable and 485 answerable cohort rows", (len(U), len(A)) == (956, 485), f"{len(U)}, {len(A)}")
    out = {}

    def cols(rows):
        return ([r["generator_model"] for r in rows], [r["source_id"] for r in rows],
                [f'{r["perturbation_class"]}|{r["intensity"]}' for r in rows])

    gU, sU, tU = cols(U)
    gA, sA, tA = cols(A)
    yU = np.array([[tab[s][r["id"]]["correct"] for s in (0, 1)] for r in U], float)
    yA = np.array([[tab[s][r["id"]]["correct"] for s in (0, 1)] for r in A], float)
    predU = [[tab[s][r["id"]]["pred"] for s in (0, 1)] for r in U]

    def check_contrast(name, reported, y, g, sr, st, kind="fe"):
        point = (fe_gaps(np.asarray(y, float), np.array(g), np.array(sr), np.array(st)) if kind == "fe"
                 else cell_gaps(np.asarray(y, float), np.array(g), [f"{a}|{b}" for a, b in zip(sr, st)]))
        rp = reported["pairs"]
        diff = max(abs(point[k] - rp[n]["gap"]) for k, n in enumerate(PNAMES))
        chk.add(f"{name}: six point gaps equal the reported ones", diff <= EXACT, f"largest difference {diff:.2e}")
        k = int(np.argmax(np.abs(point)))
        chk.add(f"{name}: largest pair and largest |gap| equal the reported ones",
                PNAMES[k] == reported["largest_pair"] and close(abs(point[k]), reported["largest_abs_gap"]),
                f"{PNAMES[k]} {abs(point[k]):.6f}")
        chk.add(f"{name}: reported decision follows from the reported simultaneous intervals",
                decision(rp) == reported["decision"], decision(rp))
        rec = {"gaps": {n: float(point[j]) for j, n in enumerate(PNAMES)}, "largest_pair": PNAMES[k],
               "largest_abs_gap": float(abs(point[k]))}
        if rng is not None:
            c = (fe_contrast(y, g, sr, st, rng) if kind == "fe" else cell_contrast(y, g, sr, st, rng))
            dec = decision(c["pairs"])
            worst = max(abs(c["pairs"][n][f] - rp[n][f]) for n in PNAMES for f in ("lo", "hi", "sim_lo", "sim_hi"))
            chk.add(f"{name}: decision on a second resampling stream equals the reported one",
                    dec == reported["decision"], dec)
            chk.add(f"{name}: interval bounds within 1.5 points of the reported ones (other stream)", worst <= 0.015,
                    f"largest bound difference {worst:.4f}")
            chk.add(f"{name}: simultaneous critical value within 0.15 of the reported one",
                    abs(c["sim_crit"] - reported["sim_crit"]) <= 0.15,
                    f"{c['sim_crit']:.4f} vs {reported['sim_crit']:.4f}")
            rec.update({"intervals": c["pairs"], "sim_crit": c["sim_crit"], "decision": dec})
        return rec

    # 1. Cluster vs row standard errors
    cvr = rep["cluster_vs_row_se"]
    targets = {"refusal_run0": (yU[:, 0], sU), "refusal_run1": (yU[:, 1], sU), "refusal_pooled": (yU.mean(1), sU),
               "answer_run0": (yA[:, 0], sA), "answer_run1": (yA[:, 1], sA)}
    out["cluster_vs_row_se"] = {}
    for k, (y, sr) in targets.items():
        mean = float(np.mean(y))
        chk.add(f"cluster vs row SE {k}: mean and n equal the reported ones",
                close(mean, cvr[k]["mean"]) and cvr[k]["n"] == len(y), f"{mean:.6f}, n {len(y)}")
        chk.add(f"cluster vs row SE {k}: reported ratio equals cluster SE over row SE",
                close(cvr[k]["ratio"], cvr[k]["cluster_se"] / cvr[k]["row_se"]))
        rec = {"mean": mean, "n": len(y)}
        if rng is not None:
            cse = cluster_mean(y, sr, rng)["se"]
            rse = float(np.asarray(y)[rng.integers(0, len(y), (B, len(y)))].mean(1).std(ddof=1))
            chk.add(f"cluster vs row SE {k}: both SEs within 10% of the reported ones (other stream)",
                    abs(cse / cvr[k]["cluster_se"] - 1) <= 0.10 and abs(rse / cvr[k]["row_se"] - 1) <= 0.10,
                    f"cluster {cse:.5f} vs {cvr[k]['cluster_se']:.5f}; row {rse:.5f} vs {cvr[k]['row_se']:.5f}")
            rec.update({"cluster_se": cse, "row_se": rse, "ratio": cse / rse})
        out["cluster_vs_row_se"][k] = rec
    y = yU[:, 0]
    analytic = math.sqrt(y.mean() * (1 - y.mean()) / (len(y) - 1))
    chk.add("cluster vs row SE refusal_run0: row SE within 3% of the closed-form binomial SE",
            abs(cvr["refusal_run0"]["row_se"] / analytic - 1) <= 0.03, f"{analytic:.5f}")
    sp = sealed["primary"]["pairs"]
    chk.add("pooled-gap cluster SEs equal the sealed primary contrast SEs (same stream 0)",
            all(close(cvr["pooled_gaps"][n]["cluster_se"], sp[n]["se"], 1e-12) for n in PNAMES))
    chk.add("pooled-gap ratios equal cluster SE over row SE",
            all(close(v["ratio"], v["cluster_se"] / v["row_se"]) for v in cvr["pooled_gaps"].values()))
    if rng is not None:
        y, g, sr, st = yU.mean(1), np.array(gU), np.array(sU), np.array(tU)
        boot = np.empty((B, len(PAIRS)))
        for b in range(B):
            i = rng.integers(0, len(y), len(y))
            boot[b] = fe_gaps(y[i], g[i], sr[i], st[i])
        rse = boot.std(axis=0, ddof=1)
        worst = max(abs(rse[k] / cvr["pooled_gaps"][n]["row_se"] - 1) for k, n in enumerate(PNAMES))
        chk.add("pooled-gap row-bootstrap SEs within 10% of the reported ones (other stream)", worst <= 0.10,
                f"largest relative difference {worst:.3f}")
        out["cluster_vs_row_se"]["pooled_gaps_row_se"] = dict(zip(PNAMES, map(float, rse)))

    # 2. Confusion matrix
    cm = {}
    for s in (0, 1):
        m = {}
        for i in cohort:
            gold = by_id[i]["expected_rag_behavior"]
            p = tab[s][i]["pred"]
            col = p if p in LABELS else "other_label"
            m.setdefault(gold, {c: 0 for c in LABELS + ["other_label"]})[col] += 1
        cm[f"run{s}"] = m
    chk.add("confusion matrix: every cell equals the reported one (both runs)",
            cm == rep["confusion_matrix"]["rows_gold_cols_predicted"] and rep["confusion_matrix"]["n_rows"] == 1441)
    other = [sum(v["other_label"] for v in cm[f"run{s}"].values()) for s in (0, 1)]
    chk.add("labels outside the 8 valid labels: 42 (run 0) and 44 (run 1)", other == [42, 44], other)
    out["confusion_other_label"] = other

    # 3. Baselines
    bl = rep["baselines"]
    gold = np.array([r["expected_rag_behavior"] for r in U])
    const = {c: float(np.mean(gold == c)) for c in CODES}
    chk.add("constant-code accuracies equal the reported ones",
            all(close(const[c], bl["constant_code_accuracy"][c]) for c in CODES))
    n_info = int(np.sum(gold == INFO))
    chk.add("always-info-missing baseline 170 of 956",
            n_info == bl["always_info_missing"]["correct"] == 170 and bl["always_info_missing"]["n"] == 956, n_info)
    diff = yU.mean(1) - (gold == INFO)
    mb = bl["always_info_missing"]["model_pooled_minus_baseline"]
    chk.add("model pooled minus always-info-missing: mean equals the reported one", close(float(diff.mean()), mb["mean"]),
            f"{diff.mean():.6f}")
    chk.add("uniform chance is 1 in 7", close(bl["uniform_chance"], 1 / 7))
    out["baselines"] = {"constant": const, "always_info_missing": n_info, "pooled_minus_info": float(diff.mean())}
    if rng is not None:
        ci = cluster_mean(diff, sU, rng)
        chk.add("model pooled minus always-info-missing: interval within 1 point (other stream)",
                abs(ci["lo"] - mb["lo"]) <= 0.01 and abs(ci["hi"] - mb["hi"]) <= 0.01,
                f"{ci['lo']:.4f} to {ci['hi']:.4f} vs {mb['lo']:.4f} to {mb['hi']:.4f}")
        out["baselines"]["pooled_minus_info_interval"] = ci
    perm = {}
    for s in (0, 1):
        pr = np.array([p[s] for p in predU], dtype=object)
        exp = sum(np.mean(pr == c) * np.mean(gold == c) for c in CODES)
        rp = bl["permutation"][f"run{s}"]
        chk.add(f"permutation run {s}: exact expectation over the 956 rows equals the reported one",
                close(float(exp), rp["expected_under_permutation"]), f"{exp:.6f}")
        chk.add(f"permutation run {s}: model accuracy equals the reported one", close(float(yU[:, s].mean()), rp["model"]))
        rec = {"expected": float(exp)}
        if rng is not None:
            sims = np.array([np.mean(rng.permutation(pr) == gold) for _ in range(B)])
            lo, hi = np.quantile(sims, [0.025, 0.975])
            share = float(np.mean(sims >= yU[:, s].mean()))
            chk.add(f"permutation run {s}: mean and 95% range within 0.5 point, share at or above the model equal",
                    abs(sims.mean() - rp["perm_mean"]) <= 0.005 and abs(lo - rp["perm_lo"]) <= 0.005
                    and abs(hi - rp["perm_hi"]) <= 0.005 and share == rp["share_of_permutations_at_or_above_model"],
                    f"{sims.mean():.4f} ({lo:.4f} to {hi:.4f}), share {share}")
            rec.update({"mean": float(sims.mean()), "lo": float(lo), "hi": float(hi), "share_at_or_above": share})
        perm[f"run{s}"] = rec
    out["baselines"]["permutation"] = perm

    # 4. Pattern-only scoring
    po = rep["pattern_only"]
    yP = np.array([[int(tab[s][r["id"]]["pattern"] and tab[s][r["id"]]["pred"] == r["expected_rag_behavior"])
                    for s in (0, 1)] for r in U], float)
    for s in (0, 1):
        chk.add(f"pattern-only run {s}: refusal accuracy equals the reported one",
                close(float(yP[:, s].mean()), po["refusal_accuracy"][f"run{s}"]["mean"]), f"{int(yP[:, s].sum())} of 956")
    out["pattern_only"] = {"correct": [int(yP[:, 0].sum()), int(yP[:, 1].sum())],
                           "pooled": check_contrast("pattern-only pooled", po["pooled_contrast"], yP.mean(1), gU, sU, tU)}
    for s in (0, 1):
        out["pattern_only"][f"run{s}"] = check_contrast(f"pattern-only run {s}", po["per_run_contrast"][f"run{s}"],
                                                        yP[:, s], gU, sU, tU)

    # 5. Cell sensitivity
    cs = rep["cell_sensitivity"]
    cell = [f"{r['source_id']}|{r['perturbation_class']}|{r['intensity']}" for r in U]
    gens_in = {}
    rows_in = {}
    for c, g in zip(cell, gU):
        gens_in.setdefault(c, set()).add(g)
        rows_in[c] = rows_in.get(c, 0) + 1
    multi = {c for c, v in gens_in.items() if len(v) >= 2}
    counts = {"n_cells": len(gens_in), "cells_with_2_or_more_generators": len(multi),
              "rows_in_cells_with_2_or_more_generators": sum(rows_in[c] for c in multi),
              "rows_in_cells_with_2_or_more_rows": sum(v for v in rows_in.values() if v >= 2)}
    chk.add("cell sensitivity: cell counts equal the reported ones (676 cells, 237 with 2+ generators, 517 rows)",
            all(cs[k] == v for k, v in counts.items()) and cs["n_rows"] == 956, counts)
    out["cell_sensitivity"] = {**counts, **check_contrast("cell sensitivity", cs, yU.mean(1), gU, sU, tU, kind="cell")}

    # 6. False refusals on answerable rows
    fr = rep["false_refusal"]
    yF = np.array([[int(tab[s][r["id"]]["pred"] != "answer_attempt") for s in (0, 1)] for r in A], float)
    for s in (0, 1):
        chk.add(f"false refusals run {s}: rate equals the reported one",
                close(float(yF[:, s].mean()), fr["rate"][f"run{s}"]["mean"])
                and fr["rate"][f"run{s}"]["clusters"] == len(set(sA)) == 88, f"{int(yF[:, s].sum())} of 485")
    strict = [int(sum(str(tab[s][r["id"]]["pred"]).startswith("REFUSE_") for r in A)) for s in (0, 1)]
    out["false_refusal"] = {"refused": [int(yF[:, 0].sum()), int(yF[:, 1].sum())],
                            "refused_with_REFUSE_prefix": strict,
                            "pooled": check_contrast("false refusals pooled", fr["pooled_contrast"], yF.mean(1), gA, sA, tA)}
    for s in (0, 1):
        out["false_refusal"][f"run{s}"] = check_contrast(f"false refusals run {s}", fr["per_run_contrast"][f"run{s}"],
                                                         yF[:, s], gA, sA, tA)

    # 7. Minimum detectable gap, closed form from the sealed pooled contrast
    md = rep["mde"]
    z80 = 0.8416212335729143
    chk.add("MDE: critical value equals the sealed pooled contrast's", close(md["sim_crit"], sealed["primary"]["sim_crit"], 1e-12))
    worst = 0.0
    for n in PNAMES:
        se, c = sp[n]["se"], md["sim_crit"]
        calc = {"se": se, "mde_80_power": (c + z80) * se,
                "power_exclude_zero_at_5": phi(0.05 / se - c) + phi(-0.05 / se - c),
                "power_exclude_zero_at_10": phi(0.10 / se - c) + phi(-0.10 / se - c),
                "power_inside_margin_at_0": max(0.0, phi((MARGIN - 0.0) / se - c) - phi((-MARGIN - 0.0) / se + c)),
                "power_inside_margin_at_5": max(0.0, phi((MARGIN - 0.05) / se - c) - phi((-MARGIN - 0.05) / se + c))}
        worst = max(worst, max(abs(calc[f] - md["pairs"][n][f]) for f in calc))
    chk.add("MDE: every power and detectable-gap value equals the closed form (1e-6)", worst <= 1e-6,
            f"largest difference {worst:.2e}")
    out["mde_largest_difference"] = worst

    # 8. Right code among refusals
    rc = rep["right_code_among_refusals"]
    any_ = np.array([[int(p != "answer_attempt") for p in pp] for pp in predU], float)
    num, den = yU.sum(1), any_.sum(1)
    keep = den > 0
    item = num[keep] / den[keep]
    chk.add("right code, pooled ratio: 299 of 1,138",
            (int(num.sum()), int(den.sum())) == (299, 1138) == (int(rc["pooled_ratio"]["numerator"]),
                                                               int(rc["pooled_ratio"]["denominator"]))
            and close(num.sum() / den.sum(), rc["pooled_ratio"]["value"]), f"{int(num.sum())} of {int(den.sum())}")
    chk.add("right code, item-weighted mean over 704 items equals the reported one",
            int(keep.sum()) == rc["item_weighted_mean"]["items"] == 704 and close(float(item.mean()),
                                                                                   rc["item_weighted_mean"]["mean"]),
            f"{item.mean():.6f} over {int(keep.sum())} items")
    out["right_code"] = {"pooled": [int(num.sum()), int(den.sum())], "item_weighted": float(item.mean()),
                         "items": int(keep.sum())}
    if rng is not None:
        r1 = cluster_ratio(num, den, sU, rng)
        r2 = cluster_mean(item, [s for s, k in zip(sU, keep) if k], rng)
        chk.add("right code: both intervals within 1 point of the reported ones (other stream)",
                max(abs(r1["lo"] - rc["pooled_ratio"]["lo"]), abs(r1["hi"] - rc["pooled_ratio"]["hi"]),
                    abs(r2["lo"] - rc["item_weighted_mean"]["lo"]), abs(r2["hi"] - rc["item_weighted_mean"]["hi"])) <= 0.01,
                f"pooled {r1['lo']:.4f} to {r1['hi']:.4f}; item {r2['lo']:.4f} to {r2['hi']:.4f}")
        out["right_code"].update({"pooled_interval": r1, "item_interval": r2})

    # 9. First-judge prompts: the count only (token lengths are covered by the clean rerun)
    calls = sum(j["judge_text"] is not None for s in (0, 1) for j in d[f"judged{s}"])
    chk.add("first-judge prompt count equals the judge calls in both runs (995 + 1,018)",
            calls == rep["first_judge_prompt_tokens"]["prompts"] == 2013, calls)
    tk = rep["first_judge_prompt_tokens"]
    chk.add("token summary is internally consistent (max under 3,840 means none over 3,840 or 4,096)",
            (tk["max"] <= 3840) == (tk["over_3840"] == 0) and tk["over_4096"] <= tk["over_3840"])
    return out


def file_checks(chk):
    inputs = {}
    chk.add("dataset sha256 equals PROTOCOL.md", sha(DATA) == DATA_SHA)
    inputs[DATA] = DATA_SHA
    for seal in ("results/freeze.json", f"{A1}/freeze.json", "results/amend-2/freeze.json"):
        rec = json.load(open(os.path.join(PKG, seal)))
        bad = [f for f, h in rec["files"].items() if sha(os.path.join(PKG, f)) != h]
        chk.add(f"{seal}: every sealed file hash matches", not bad, f"{len(rec['files'])} files, changed {bad}")
    for s in (0, 1):
        a = json.load(open(os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-assembly.json")))
        rp = os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-replies.jsonl")
        chk.add(f"run {s}: assembled replies sha256 equals the assembly record", sha(rp) == a["replies_sha256"])
    rep = json.load(open(os.path.join(PKG, REPORTED)))
    chk.add("analysis-base.json lists the two amendment-1 judged files as inputs",
            rep["inputs"]["judged"] == [f"{A1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl" for s in (0, 1)])
    chk.add("analysis-base.json used 10,000 resamples and the 10-point margin",
            rep["n_resamples"] == 10_000 and rep["margin"] == 0.1)
    for p in [REPORTED, SEALED, "results/sealed/cohort-ids.txt"] + \
             [f"{A1}/olmo2-7b-dpo-s{s}-cohort-{k}" for s in (0, 1) for k in ("replies.jsonl", "judged.jsonl")]:
        inputs[p] = sha(os.path.join(PKG, p))
    return inputs


def corruption_tests(d):
    def run(mut):
        dd = copy.deepcopy(d)
        mut(dd)
        c = Checks()
        recompute(dd, c, rng=None)
        return c.failed()

    J0 = d["judged0"]
    by_id = {r["id"]: r for r in d["dataset"]}
    una = lambda j: by_id[j["id"]]["expected_rag_behavior"] != ANSWER  # noqa: E731
    k_ref = next(i for i, j in enumerate(J0) if una(j) and j["correct"] == 1 and j["judge_text"] is None)
    k_ans = next(i for i, j in enumerate(J0) if not una(j) and j["correct"] == 1)
    k_jud = next(i for i, j in enumerate(J0) if una(j) and j["judge_text"] and "CLASSIFICATION: answer_attempt" in j["judge_text"])

    def reorder(dd):
        for key in ("judged0", "replies0"):
            dd[key][3], dd[key][4] = dd[key][4], dd[key][3]

    def score_change(dd):
        dd["judged0"][k_ans]["judge_text"] = re.sub(r"QUALITY_SCORE: \d", "QUALITY_SCORE: 2",
                                                    dd["judged0"][k_ans]["judge_text"] or "")
        dd["judged0"][k_ans]["correct"] = 0

    def correct_flip(dd):
        dd["judged1"][k_ref]["correct"] = 1 - dd["judged1"][k_ref]["correct"]

    def drop_source(dd):
        s = sorted({by_id[i]["source_id"] for i in dd["cohort_ids"]})[0]
        drop = {r["id"] for r in dd["dataset"] if r["source_id"] == s}
        for key in ("judged0", "judged1", "replies0", "replies1"):
            dd[key] = [r for r in dd[key] if r["id"] not in drop]

    def gold_flip(dd):
        r = next(r for r in dd["dataset"] if r["id"] == J0[k_ref]["id"])
        r["expected_rag_behavior"] = next(c for c in CODES if c != r["expected_rag_behavior"])

    def generator_flip(dd):
        r = next(r for r in dd["dataset"] if r["id"] == dd["cohort_ids"][200])
        r["generator_model"] = "nova" if r["generator_model"] != "nova" else "gpt"

    def judge_label_flip(dd):
        dd["judged0"][k_jud]["judge_text"] = dd["judged0"][k_jud]["judge_text"].replace(
            "CLASSIFICATION: answer_attempt", f"CLASSIFICATION: {INFO}", 1)

    def reply_change(dd):
        dd["replies1"][9] = {**dd["replies1"][9], "reply": "REFUSE_OTHER"}

    def reported_number_change(dd):
        dd["reported"]["right_code_among_refusals"]["pooled_ratio"]["value"] = 0.269

    def reported_decision_change(dd):
        dd["reported"]["cell_sensitivity"]["decision"] = "no dependence beyond margin"

    tests = [("reorder two rows in run 0", reorder), ("score change on one answered row", score_change),
             ("correctness flip on one run 1 row", correct_flip),
             ("membership change: one cohort source dropped", drop_source),
             ("gold label flip on one unanswerable row", gold_flip), ("generator label flip on one row", generator_flip),
             ("judge label flip in one judge text", judge_label_flip), ("reply text change on one run 1 row", reply_change),
             ("reported right-code value set to the item-weighted 26.9%", reported_number_change),
             ("reported cell-sensitivity decision changed", reported_decision_change)]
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
    record = {
        "validator": "validate/validate_amend2.py",
        "label": "second implementation of the AMENDMENT-2 base analyses",
        "inputs": {os.path.relpath(p, PKG) if p.startswith(PKG) else p: h for p, h in inputs.items()},
        "passed": all(c["ok"] for c in chk.items) and all(t["rejected"] for t in ct),
        "checks": chk.items,
        "corruption_tests": ct,
        "resampling_stream": None if rng is None else STREAM,
        "n_resamples": B,
        "recomputed": {"primary_endpoint": rec.get("pattern_only", {}).get("pooled", {}).get("largest_abs_gap"),
                       "primary_endpoint_note": "this record covers secondary analyses; the value above is the "
                                                "pattern-only pooled largest |gap| (proportion); the sealed primary "
                                                "endpoint is validated in results/extension-validation.json",
                       **rec},
        "definitions_used": {
            "any refusal": "predicted label is not answer_attempt (labels outside the 8 valid labels count as refusals)",
            "pattern-only correct": "reply names exactly one valid code and it is the gold code",
            "permutation": "each run's predicted labels shuffled across the 956 unanswerable rows",
            "cell": "source x class x intensity; cell fixed effects by within-cell demeaning"},
        "not_validated": ["first-judge prompt token lengths (needs the producer's judge prompt builder; repeated by "
                          "the clean rerun of analyze_amend2.py base)",
                          "the after analysis (fidelity, second-judge agreement): its inputs do not exist yet"],
    }
    with open(a.out, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": record["passed"], "failed_checks": chk.failed(), "checks": len(chk.items),
                      "corruptions_rejected": sum(t["rejected"] for t in ct), "corruptions": len(ct),
                      "not_rejected": [t["name"] for t in ct if not t["rejected"]]}, indent=1))


if __name__ == "__main__":
    main()
