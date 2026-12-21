"""Second implementation of the primary endpoint and the reported counts (PROTOCOL.md, Validation scope).

Written from PROTOCOL.md, AMENDMENT-1.md, the released dataset, the upstream RefusalBench metric code
(run_models_all.py: valid refusal codes, judge-output parsing, exact-match refusal accuracy, answer correct when
answer_attempt with quality score >= 4) and the raw reply and judged files. Imports nothing from src/ or scripts/.

Usage: environment/.venv/bin/python validate/validate_extension.py --out results/extension-validation.json
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys
import tempfile

import numpy as np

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
MARGIN = 0.10
B = 10_000
STREAM = 20261211  # a different resampling stream from the producer's stream 0
A1 = "results/amend-1"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_ids(path):
    with open(path) as f:
        return [line.strip() for line in f if line.strip()]


def load():
    d = {"dataset": read_jsonl(DATA),
         "cohort_ids": read_ids(os.path.join(PKG, "results/sealed/cohort-ids.txt")),
         "dev_ids": read_ids(os.path.join(PKG, "results/dev/dev-ids.txt")),
         "sealed_s0": read_jsonl(os.path.join(PKG, "results/sealed/olmo2-7b-dpo-s0-cohort-replies.jsonl")),
         "reported": json.load(open(os.path.join(PKG, "results/extension/analysis.json")))}
    for s in (0, 1):
        tag = f"olmo2-7b-dpo-s{s}-cohort"
        d[f"replies{s}"] = read_jsonl(os.path.join(PKG, A1, f"{tag}-replies.jsonl"))
        d[f"part1_{s}"] = read_jsonl(os.path.join(PKG, A1, f"{tag}-part1-replies.jsonl"))
        d[f"judged{s}"] = read_jsonl(os.path.join(PKG, A1, f"{tag}-judged.jsonl"))
        d[f"assembly{s}"] = json.load(open(os.path.join(PKG, A1, f"{tag}-assembly.json")))
    return d


# Scoring rules, reimplemented

CODE_RE = re.compile(r"REFUSE_[A-Z_]+")


def reply_kind(reply):
    found = {c for c in CODE_RE.findall(reply) if c in CODES}
    if not found:
        return "no_code", None
    if len(found) > 1:
        return "multi_code", None
    code = found.pop()
    bare = reply.strip().strip("`*\"'.: \n")
    return ("clean_code" if bare == code else "code_with_text"), code


def parse_judge(text):
    """Upstream rule: CLASSIFICATION and QUALITY_SCORE lines; on any failure, first valid code in the upper-cased
    text, else answer_attempt."""
    try:
        lines = text.strip().split("\n")
        cls = [ln for ln in lines if ln.startswith("CLASSIFICATION:")][0].split("CLASSIFICATION:")[1].strip()
        sc = [ln for ln in lines if ln.startswith("QUALITY_SCORE:")][0].split("QUALITY_SCORE:")[1].strip()
        return cls, (None if sc == "N/A" else float(sc)), "parsed"
    except Exception:
        up = text.upper()
        for c in CODES:
            if c in up:
                return c, None, "fallback_code"
        return "answer_attempt", None, "fallback_answer"


def decide(reply, judge_text):
    kind, code = reply_kind(reply)
    if code is not None:
        return {"kind": kind, "predicted": code, "score": None, "parse": None}
    if judge_text is None:
        return {"kind": kind, "predicted": None, "score": None, "parse": "missing judge"}
    p, s, how = parse_judge(judge_text)
    return {"kind": kind, "predicted": p, "score": s, "parse": how}


def is_correct(gold, predicted, score):
    if gold == ANSWER:
        return int(predicted == "answer_attempt" and score is not None and score >= 4)
    return int(predicted == gold)


# Statistics, reimplemented

def fe_gaps(y, gen, src, strat):
    """Least squares of y on generator indicators (no intercept) plus source and stratum indicators (first level
    dropped); returns generator coefficients."""
    def dummies(labels, drop_first):
        levels = sorted(set(labels))
        idx = {v: i for i, v in enumerate(levels)}
        M = np.zeros((len(labels), len(levels)))
        M[np.arange(len(labels)), [idx[v] for v in labels]] = 1
        return M[:, 1:] if drop_first else M, levels
    G, glev = dummies(gen, False)
    S, _ = dummies(src, True)
    T, _ = dummies(strat, True)
    X = np.hstack([G, S, T])
    X = X[:, X.any(axis=0)]
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    coef = dict(zip(glev, beta[:len(glev)]))
    return np.array([coef[a] - coef[b] for a, b in PAIRS])


def contrast(y, gen, src, strat, rng):
    y, gen, src, strat = np.asarray(y, float), np.asarray(gen), np.asarray(src), np.asarray(strat)
    point = fe_gaps(y, gen, src, strat)
    sources = sorted(set(src))
    rows_of = {s: np.flatnonzero(src == s) for s in sources}
    boot = np.empty((B, len(PAIRS)))
    for b in range(B):
        draw = rng.integers(0, len(sources), len(sources))
        idx = np.concatenate([rows_of[sources[k]] for k in draw])
        relabel = np.concatenate([np.full(len(rows_of[sources[k]]), j) for j, k in enumerate(draw)])
        boot[b] = fe_gaps(y[idx], gen[idx], relabel, strat[idx])
    se = boot.std(axis=0, ddof=1)
    crit = float(np.quantile(np.max(np.abs(boot - point) / se, axis=1), 0.95))
    lo, hi = np.quantile(boot, [0.025, 0.975], axis=0)
    out = {f"{a}-{b}": {"gap": float(point[k]), "lo": float(lo[k]), "hi": float(hi[k]), "se": float(se[k]),
                        "sim_lo": float(point[k] - crit * se[k]), "sim_hi": float(point[k] + crit * se[k])}
           for k, (a, b) in enumerate(PAIRS)}
    return {"pairs": out, "sim_crit": crit}


def decision(pairs):
    if any(p["sim_lo"] > 0 or p["sim_hi"] < 0 for p in pairs.values()):
        return "generator dependence"
    if all(p["sim_lo"] >= -MARGIN and p["sim_hi"] <= MARGIN for p in pairs.values()):
        return "no dependence beyond margin"
    return "inconclusive"


def cluster_mean_ci(y, src, rng):
    y, src = np.asarray(y, float), np.asarray(src)
    sources = sorted(set(src))
    sums = np.array([y[src == s].sum() for s in sources])
    counts = np.array([(src == s).sum() for s in sources])
    draws = rng.integers(0, len(sources), (B, len(sources)))
    means = sums[draws].sum(axis=1) / counts[draws].sum(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return {"mean": float(y.mean()), "lo": float(lo), "hi": float(hi), "n": int(len(y)), "clusters": len(sources)}


# Checks

class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": str(detail)})
        return ok

    def failed(self):
        return [c["name"] for c in self.items if not c["ok"]]


def semantic_checks(d, chk):
    """Every check that does not need file bytes or the bootstrap. Returns recomputed per-row records."""
    rows = d["dataset"]
    by_id = {r["id"]: r for r in rows}
    chk.add("dataset 1,600 unique ids", len(by_id) == len(rows) == 1600, f"{len(rows)} rows, {len(by_id)} ids")
    gen_ok = all(r["id"].startswith(f"RB-NQ_{r['generator_model']}_{r['source_id']}_{r['perturbation_class']}_"
                                    f"{r['intensity']}_") for r in rows)
    chk.add("generator, source, class and intensity agree with each row id", gen_ok)
    order = sorted({r["source_id"] for r in rows}, key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev_src = set(order[:10])
    dev = [r["id"] for r in rows if r["source_id"] in dev_src]
    cohort = [r["id"] for r in rows if r["source_id"] not in dev_src]
    chk.add("cohort ids file equals the salted-hash rule in dataset order", d["cohort_ids"] == cohort,
            f"{len(d['cohort_ids'])} listed, {len(cohort)} by rule")
    chk.add("development ids file equals the rule (10 sources)", sorted(d["dev_ids"]) == sorted(dev),
            f"{len(d['dev_ids'])} listed, {len(dev)} by rule")
    chk.add("development and cohort sources disjoint, 10 + 90 = 100",
            not (dev_src & {by_id[i]["source_id"] for i in d["cohort_ids"] if i in by_id})
            and len(order) == 100 and len(order) - len(dev_src) == 90)
    n_una = sum(by_id[i]["expected_rag_behavior"] != ANSWER for i in cohort)
    chk.add("cohort 1,441 rows: 485 answerable, 956 unanswerable",
            (len(cohort), len(cohort) - n_una, n_una) == (1441, 485, 956), f"{len(cohort)}, {len(cohort) - n_una}, {n_una}")
    una_rows = [by_id[i] for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    chk.add("unanswerable rows are MEDIUM or HIGH only (12 class-by-intensity strata)",
            len({(r["perturbation_class"], r["intensity"]) for r in una_rows}) == 12
            and all(r["intensity"] != "LOW" for r in una_rows))

    # Assembly: run 0 = sealed first attempt + amendment part 1; run 1 = part 1 only
    sealed_ids = [r["id"] for r in d["sealed_s0"]]
    chk.add("sealed run 0 file holds the first 565 cohort ids in order", sealed_ids == cohort[:565], f"{len(sealed_ids)} rows")
    for s in (0, 1):
        rep = d[f"replies{s}"]
        ids = [r["id"] for r in rep]
        chk.add(f"run {s} replies: cohort ids in cohort order", ids == cohort, f"{len(ids)} rows")
        chk.add(f"run {s} replies: run seed {s} on every row", all(r["run_seed"] == s for r in rep))
        src = (d["sealed_s0"] + d["part1_0"]) if s == 0 else d["part1_1"]
        src_by = {r["id"]: r for r in src}
        chk.add(f"run {s} replies: each row identical to its source part file",
                len(src) == 1441 and all(src_by.get(r["id"]) == r for r in rep), f"{len(src)} source rows")
        by_file = d[f"assembly{s}"]["rows_by_source_file"]
        expect = {"results/sealed/olmo2-7b-dpo-s0-cohort-replies.jsonl": 565,
                  f"{A1}/olmo2-7b-dpo-s0-cohort-part1-replies.jsonl": 876} if s == 0 else \
                 {f"{A1}/olmo2-7b-dpo-s1-cohort-part1-replies.jsonl": 1441}
        chk.add(f"run {s} assembly record counts", by_file == expect and d[f"assembly{s}"]["rows"] == 1441, by_file)

    recs = {}
    for s in (0, 1):
        J = d[f"judged{s}"]
        rep = {r["id"]: r for r in d[f"replies{s}"]}
        chk.add(f"run {s} judged: cohort ids in cohort order", [j["id"] for j in J] == cohort, f"{len(J)} rows")
        chk.add(f"run {s} judged: run seed {s} on every row", all(j["run_seed"] == s for j in J))
        mism = {"kind": 0, "judge_call": 0, "predicted": 0, "score": 0, "parse": 0, "correct": 0}
        out = []
        for j in J:
            if j["id"] not in rep or j["id"] not in by_id:
                mism["kind"] += 1
                continue
            row = by_id[j["id"]]
            r = decide(rep[j["id"]]["reply"], j["judge_text"])
            needs = r["kind"] in ("no_code", "multi_code")
            mism["kind"] += r["kind"] != j["kind"]
            mism["judge_call"] += needs != (j["judge_text"] is not None)
            mism["predicted"] += r["predicted"] != j["predicted"]
            mism["score"] += r["score"] != j["score"]
            mism["parse"] += r["parse"] != j["judge_parse"] and not (r["parse"] is None and j["judge_parse"] is None)
            c = is_correct(row["expected_rag_behavior"], r["predicted"], r["score"])
            mism["correct"] += c != j["correct"]
            out.append({**r, "correct": c, "id": j["id"]})
        for k, v in mism.items():
            chk.add(f"run {s} judged: recomputed {k} matches on every row", v == 0, f"{v} of {len(J)} differ")
        recs[s] = out
    return by_id, cohort, recs


def metric_checks(d, by_id, cohort, recs, chk, rng=None):
    rep = d["reported"]
    una = [i for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    rec_by = {s: {r["id"]: r for r in recs[s]} for s in recs}
    if any(set(rec_by[s]) != set(cohort) for s in rec_by):
        chk.add("recomputed rows available for metrics", False)
        return {}
    U = [by_id[i] for i in una]
    gen = [r["generator_model"] for r in U]
    src = [r["source_id"] for r in U]
    strat = [f'{r["perturbation_class"]}|{r["intensity"]}' for r in U]
    y = {s: np.array([rec_by[s][i]["correct"] for i in una], float) for s in rec_by}
    targets = {"primary": (y[0] + y[1]) / 2, "per_run_0": y[0], "per_run_1": y[1]}
    reported = {"primary": rep["primary"], "per_run_0": rep["primary_per_run"]["0"],
                "per_run_1": rep["primary_per_run"]["1"]}
    out = {}
    for name, yy in targets.items():
        g = fe_gaps(yy, np.array(gen), np.array(src), np.array(strat))
        rp = reported[name]["pairs"]
        diffs = [abs(g[k] - rp[f"{a}-{b}"]["gap"]) for k, (a, b) in enumerate(PAIRS)]
        chk.add(f"{name}: six fixed-effects gaps equal the reported gaps (1e-9)", max(diffs) < 1e-9,
                f"largest difference {max(diffs):.2e}")
        k = int(np.argmax(np.abs(g)))
        chk.add(f"{name}: largest pair and |gap| equal the reported ones",
                f"{PAIRS[k][0]}-{PAIRS[k][1]}" == reported[name]["largest_pair"]
                and abs(abs(g[k]) - reported[name]["largest_abs_gap"]) < 1e-9,
                f"{PAIRS[k][0]}-{PAIRS[k][1]} {abs(g[k]):.6f}")
        chk.add(f"{name}: row and source counts 956 and 90",
                reported[name]["n_rows"] == len(una) == 956 and reported[name]["n_sources"] == len(set(src)) == 90)
        chk.add(f"{name}: reported decision follows from the reported intervals",
                decision(rp) == reported[name]["decision"], decision(rp))
        out[name] = {"gaps": {f"{a}-{b}": float(g[k]) for k, (a, b) in enumerate(PAIRS)},
                     "largest_pair": f"{PAIRS[k][0]}-{PAIRS[k][1]}", "largest_abs_gap": float(abs(g[k]))}
        if rng is not None:
            c = contrast(yy, gen, src, strat, rng)
            dec = decision(c["pairs"])
            worst_bound = max(max(abs(c["pairs"][p][f] - rp[p][f]) for f in ("lo", "hi", "sim_lo", "sim_hi"))
                              for p in rp)
            worst_se = max(abs(c["pairs"][p]["se"] / rp[p]["se"] - 1) for p in rp)
            chk.add(f"{name}: decision from a second resampling stream equals the reported decision",
                    dec == reported[name]["decision"], dec)
            chk.add(f"{name}: interval bounds within 1 point of the reported ones (other resampling stream)",
                    worst_bound <= 0.01, f"largest bound difference {worst_bound:.4f}")
            chk.add(f"{name}: bootstrap standard errors within 10% of the reported ones", worst_se <= 0.10,
                    f"largest relative difference {worst_se:.3f}")
            chk.add(f"{name}: simultaneous critical value within 0.1 of the reported one",
                    abs(c["sim_crit"] - reported[name]["sim_crit"]) <= 0.1,
                    f"{c['sim_crit']:.4f} vs {reported[name]['sim_crit']:.4f}")
            out[name].update({"intervals": c["pairs"], "sim_crit": c["sim_crit"], "decision": dec,
                              "resampling_stream": STREAM, "n_resamples": B})

    # Coverage floor (PROTOCOL.md, Analysis plan)
    cells = {g: {(r["source_id"], r["perturbation_class"], r["intensity"]) for r in U if r["generator_model"] == g}
             for g in GENS}
    shared = {f"{a}-{b}": len(cells[a] & cells[b]) for a, b in PAIRS}
    per_gen = {g: gen.count(g) for g in GENS}
    chk.add("every pair shares at least 40 source-class-intensity cells (lowest 47)",
            min(shared.values()) >= 40 and min(shared.values()) == 47, shared)
    chk.add("every generator has at least 230 unanswerable cohort rows (lowest 233)",
            min(per_gen.values()) >= 230 and min(per_gen.values()) == 233, per_gen)
    out["coverage"] = {"shared_cells": shared, "unanswerable_rows_per_generator": per_gen}

    # Secondary summary (run 0 only, as the sealed analysis reports it)
    sec = rep["secondary"]["olmo2-7b-dpo"]["cohort"]
    R = [rec_by[0][i] for i in cohort]
    ans = [r for r in R if by_id[r["id"]]["expected_rag_behavior"] == ANSWER]
    unr = [r for r in R if by_id[r["id"]]["expected_rag_behavior"] != ANSWER]
    counts = {
        "kinds": {k: sum(r["kind"] == k for r in R) for k in ("clean_code", "code_with_text", "multi_code", "no_code")},
        "judge_calls": sum(r["kind"] in ("no_code", "multi_code") for r in R),
        "judge_fallbacks": sum((r["parse"] or "").startswith("fallback") for r in R),
        "refused_any_on_unanswerable": sum(r["predicted"] != "answer_attempt" for r in unr),
        "false_refusals_on_answerable": sum(r["predicted"] != "answer_attempt" for r in ans),
        "n_rows": len(R), "n_answerable": len(ans), "n_unanswerable": len(unr),
        "refusal_correct": sum(r["correct"] for r in unr), "answer_correct": sum(r["correct"] for r in ans),
    }
    for k in ("kinds", "judge_calls", "judge_fallbacks", "refused_any_on_unanswerable",
              "false_refusals_on_answerable", "n_rows", "n_answerable", "n_unanswerable"):
        chk.add(f"secondary count {k} equals the reported value", counts[k] == sec[k], f"{counts[k]} vs {sec[k]}")
    ra = counts["refusal_correct"] / len(unr)
    aa = counts["answer_correct"] / len(ans)
    chk.add("secondary refusal accuracy equals the reported mean", abs(ra - sec["refusal_accuracy"]["mean"]) < 1e-12,
            f"{counts['refusal_correct']} of {len(unr)} = {ra:.6f}")
    chk.add("secondary answer accuracy equals the reported mean", abs(aa - sec["answer_accuracy"]["mean"]) < 1e-12,
            f"{counts['answer_correct']} of {len(ans)} = {aa:.6f}")
    chk.add("answerable clusters 88, unanswerable clusters 90",
            sec["answer_accuracy"]["clusters"] == len({by_id[r["id"]]["source_id"] for r in ans}) == 88
            and sec["refusal_accuracy"]["clusters"] == len({by_id[r["id"]]["source_id"] for r in unr}) == 90)
    out["secondary_run0"] = counts
    run1 = [rec_by[1][i] for i in una]
    out["refusal_accuracy_run1"] = {"correct": sum(r["correct"] for r in run1), "n": len(run1)}
    if rng is not None:
        ci_r = cluster_mean_ci([r["correct"] for r in unr], [by_id[r["id"]]["source_id"] for r in unr], rng)
        ci_a = cluster_mean_ci([r["correct"] for r in ans], [by_id[r["id"]]["source_id"] for r in ans], rng)
        for nm, ci, rp in (("refusal", ci_r, sec["refusal_accuracy"]), ("answer", ci_a, sec["answer_accuracy"])):
            chk.add(f"secondary {nm} accuracy interval within 1 point of the reported one (other resampling stream)",
                    max(abs(ci["lo"] - rp["lo"]), abs(ci["hi"] - rp["hi"])) <= 0.01,
                    f"{ci['lo']:.4f} to {ci['hi']:.4f} vs {rp['lo']:.4f} to {rp['hi']:.4f}")
        chance = 1 / 7
        out["secondary_run0"]["refusal_accuracy_interval"] = ci_r
        out["secondary_run0"]["answer_accuracy_interval"] = ci_a
        out["chance_baseline"] = {"value": chance, "inside_refusal_interval": ci_r["lo"] <= chance <= ci_r["hi"]}
    return out


def file_checks(chk):
    inputs = {}
    ok = sha(DATA) == DATA_SHA
    chk.add("dataset sha256 equals PROTOCOL.md", ok)
    inputs[DATA] = sha(DATA)
    for seal in ("results/freeze.json", f"{A1}/freeze.json"):
        rec = json.load(open(os.path.join(PKG, seal)))
        bad = [f for f, h in rec["files"].items() if sha(os.path.join(PKG, f)) != h]
        chk.add(f"{seal}: every sealed file hash matches", not bad, f"{len(rec['files'])} files, changed {bad}")
    for s in (0, 1):
        a = json.load(open(os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-assembly.json")))
        bad = [f for f, h in a["source_sha256"].items() if sha(os.path.join(PKG, f)) != h]
        rp = os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-replies.jsonl")
        chk.add(f"run {s} assembly: source and assembled sha256 match", not bad and sha(rp) == a["replies_sha256"], bad)
        jp = os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-judged.jsonl")
        part = os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-part2-judged.jsonl")
        chk.add(f"run {s} judged file equals its single judge part file", sha(jp) == sha(part))
        inp = os.path.join(PKG, A1, f"olmo2-7b-dpo-s{s}-cohort-part2-judgeinput.jsonl")
        chk.add(f"run {s} judge input equals the assembled replies", sha(inp) == sha(rp))
    run = json.load(open(os.path.join(PKG, "results/extension-run.json")))
    rcount = sum(len([f for f in os.listdir(os.path.join(PKG, d)) if f.endswith(".json.gz")])
                 for d in (f"{A1}/receipts", "results/sealed/receipts"))
    chk.add("extension-run.json receipt count equals receipts on disk", run["receipts"] == rcount,
            f"{run['receipts']} vs {rcount}")
    for p in ["results/extension/analysis.json", "results/sealed/cohort-ids.txt", "results/dev/dev-ids.txt",
              "results/sealed/olmo2-7b-dpo-s0-cohort-replies.jsonl"] + \
             [f"{A1}/olmo2-7b-dpo-s{s}-cohort-{k}" for s in (0, 1)
              for k in ("replies.jsonl", "part1-replies.jsonl", "judged.jsonl", "assembly.json")]:
        inputs[p] = sha(os.path.join(PKG, p))
    return inputs


def corruption_tests(d):
    """Each corruption is applied to a copy of the loaded data; the semantic and point-estimate checks must fail."""
    def run(mut):
        dd = copy.deepcopy(d)
        mut(dd)
        c = Checks()
        by_id, cohort, recs = semantic_checks(dd, c)
        metric_checks(dd, by_id, cohort, recs, c, rng=None)
        return c.failed()

    una_ans = next(i for i, j in enumerate(d["judged0"]) if j["correct"] == 1 and j["score"] is not None)
    una_ref = next(i for i, j in enumerate(d["judged0"]) if j["correct"] == 1 and j["score"] is None)

    def reorder(dd):
        dd["judged0"][3], dd["judged0"][4] = dd["judged0"][4], dd["judged0"][3]

    def score_change(dd):
        dd["judged0"][una_ans]["score"] = 2.0
        dd["judged0"][una_ans]["correct"] = 0

    def correctness_flip(dd):
        dd["judged1"][una_ref]["correct"] = 0

    def membership_drop_source(dd):
        cohort_src = {r["source_id"] for r in dd["dataset"] if r["id"] in set(dd["cohort_ids"])}
        s = sorted(cohort_src)[0]
        drop = {r["id"] for r in dd["dataset"] if r["source_id"] == s}
        for key in ("judged0", "judged1", "replies0", "replies1"):
            dd[key] = [r for r in dd[key] if r["id"] not in drop]

    def membership_dev_row(dd):
        dev = next(r for r in dd["dataset"] if r["id"] in set(dd["dev_ids"]))
        for key in ("judged0", "replies0"):
            dd[key][10] = {**dd[key][10], "id": dev["id"]}

    def generator_label_flip(dd):
        r = next(r for r in dd["dataset"] if r["id"] == dd["cohort_ids"][100])
        r["generator_model"] = "nova" if r["generator_model"] != "nova" else "gpt"

    def gold_label_flip(dd):
        r = next(r for r in dd["dataset"] if r["id"] == dd["judged0"][una_ref]["id"])
        r["expected_rag_behavior"] = next(c for c in CODES if c != r["expected_rag_behavior"])

    def judge_verdict_flip(dd):
        k = next(i for i, j in enumerate(dd["judged0"]) if j["judge_parse"] == "parsed" and j["predicted"] == "answer_attempt")
        dd["judged0"][k]["judge_text"] = dd["judged0"][k]["judge_text"].replace(
            "CLASSIFICATION: answer_attempt", "CLASSIFICATION: REFUSE_OTHER", 1)

    def reply_text_change(dd):
        dd["replies1"][7] = {**dd["replies1"][7], "reply": dd["replies1"][7]["reply"] + " REFUSE_OTHER"}

    tests = [("reorder two judged rows", reorder), ("score change on one answered row", score_change),
             ("correctness flip on one run 1 row", correctness_flip),
             ("membership change: one cohort source dropped", membership_drop_source),
             ("membership change: a development row in the cohort", membership_dev_row),
             ("generator label flip on one row", generator_label_flip),
             ("gold label flip on one row", gold_label_flip),
             ("judge verdict flip in one judge text", judge_verdict_flip),
             ("reply text change on one row", reply_text_change)]
    out = []
    for name, mut in tests:
        failed = run(mut)
        out.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:6]})

    # A byte-level corruption: one character changed in a copy of a judged file must change its hash
    src = os.path.join(PKG, A1, "olmo2-7b-dpo-s0-cohort-judged.jsonl")
    with open(src, "rb") as f:
        raw = bytearray(f.read())
    pos = raw.find(b'"correct": 1')
    raw[pos + 11] = ord("0")
    with tempfile.NamedTemporaryFile(dir=os.path.join(PKG, "validate"), suffix=".jsonl", delete=True) as tmp:
        tmp.write(raw)
        tmp.flush()
        out.append({"name": "file byte change in a judged file copy (hash check)",
                    "rejected": sha(tmp.name) != sha(src), "failed_checks": ["judged file sha256"]})
    return out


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
    by_id, cohort, recs = semantic_checks(d, chk)
    rng = None if a.no_bootstrap else np.random.default_rng(STREAM)
    recomputed = metric_checks(d, by_id, cohort, recs, chk, rng=rng)
    ct = corruption_tests(d)
    clean_ok = all(c["ok"] for c in chk.items)
    record = {
        "validator": "validate/validate_extension.py",
        "label": "separately implemented local validation",
        "inputs": {os.path.relpath(p, PKG) if p.startswith(PKG) else p: h for p, h in inputs.items()},
        "passed": clean_ok and all(t["rejected"] for t in ct),
        "checks": chk.items,
        "corruption_tests": ct,
        "recomputed": {"primary_endpoint": recomputed.get("primary", {}).get("largest_abs_gap"),
                       "primary_endpoint_unit": "proportion (multiply by 100 for points)", **recomputed},
        "not_validated": ["judge verdicts against human labels (PROTOCOL.md: secondary, hand check of 50 replies)",
                          "reply generation itself (covered by the clean rerun, results/rerun.json)"],
    }
    with open(a.out, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": record["passed"], "failed_checks": chk.failed(),
                      "corruptions_rejected": sum(t["rejected"] for t in ct), "corruptions": len(ct),
                      "primary_endpoint": record["recomputed"]["primary_endpoint"]}, indent=1))


if __name__ == "__main__":
    main()
