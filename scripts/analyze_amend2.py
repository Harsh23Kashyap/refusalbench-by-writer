"""AMENDMENT-2 analyses. Usage: analyze_amend2.py base | after

base (no new model output; the two tier 1 judged files and the released dataset):
  cluster vs row standard errors, code-by-class confusion matrix with constant-code and permutation baselines,
  pattern-only scoring, source x class x intensity cell sensitivity, false-refusal contrast on answerable rows,
  minimum detectable gap and equivalence power at 5 and 10 points, the two right-code-among-refusals estimators,
  and a token count of every first-judge prompt against num_ctx 4096.
after (needs the amendment-2 driver outputs): full 1,600-row fidelity of OLMo-2-1124-7B-DPO against
  BASELINE_FIDELITY.md, and agreement of the second judge with the first, with the primary contrast re-scored.
Each mode writes one new file in results/amend-2/ and refuses to overwrite it.
"""
import json
import math
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
from prt.integrity import check_seal, open_new  # noqa: E402
from rb import data, score, stats  # noqa: E402
from rb.cli import summarize  # noqa: E402
from rb.prompts import VALID_CODES  # noqa: E402

A1 = os.path.join(PKG, "results", "amend-1")
RUN = os.path.join(PKG, "results", "amend-2")
N = 10_000
MARGIN = 0.10
INFO = "REFUSE_INFO_MISSING_IN_CONTEXT"
TOKENIZER = "../../cache/models/Qwen-Qwen2.5-7B-Instruct-tokenizer-a09a354"
PAPER = {"refusal": 0.164, "answer": 0.524}


def jl(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def by_id(path):
    return {j["id"]: j for j in jl(path)}


def stratum(r):
    return f'{r["perturbation_class"]}|{r["intensity"]}'


def fe_contrast(rows, y):
    c = stats.generator_contrast(np.asarray(y, float), [r["generator_model"] for r in rows],
                                 [r["source_id"] for r in rows], [stratum(r) for r in rows], N, seed=0)
    c["decision"] = stats.decision(c, MARGIN)
    return c


def row_boot_gaps(rows, y):
    """Six fixed-effects gaps with rows resampled individually (fixed-effect labels kept)."""
    y = np.asarray(y, float)
    gen = np.array([r["generator_model"] for r in rows])
    src = np.array([r["source_id"] for r in rows])
    st = np.array([stratum(r) for r in rows])
    rng = np.random.default_rng(0)
    keys = [f"{a}-{b}" for a, b in stats.PAIRS]
    boot = np.empty((N, len(keys)))
    for b in range(N):
        i = rng.integers(0, len(y), len(y))
        d = stats.pair_diffs(stats.generator_effects(y[i], gen[i], src[i], st[i]))
        boot[b] = [d[k] for k in keys]
    return dict(zip(keys, map(float, boot.std(0, ddof=1))))


def cell_effects(y, gen, groups):
    """Generator effects within source x class x intensity cells (within-cell demeaning)."""
    cnt = np.bincount(groups)

    def dm(v):
        return v - (np.bincount(groups, weights=v) / np.maximum(cnt, 1))[groups]

    X = np.column_stack([dm((gen == g).astype(float)) for g in stats.GENERATORS[1:]])
    beta, *_ = np.linalg.lstsq(X, dm(y), rcond=None)
    eff = {"claude": 0.0}
    eff.update({g: float(beta[i]) for i, g in enumerate(stats.GENERATORS[1:])})
    return eff


def cell_contrast(rows, y):
    y = np.asarray(y, float)
    gen = np.array([r["generator_model"] for r in rows])
    src = np.array([r["source_id"] for r in rows])
    st_ids, st = np.unique([stratum(r) for r in rows], return_inverse=True)
    s_ids, s_inv = np.unique(src, return_inverse=True)
    ns = len(st_ids)
    point = stats.pair_diffs(cell_effects(y, gen, s_inv * ns + st))
    cells, inv = np.unique(s_inv * ns + st, return_inverse=True)
    size = np.bincount(inv)[inv]
    multi_gen = {c for c in cells if len(set(gen[(s_inv * ns + st) == c])) > 1}
    idx_by = [np.flatnonzero(s_inv == k) for k in range(len(s_ids))]
    rng = np.random.default_rng(0)
    keys = list(point)
    boot = np.empty((N, len(keys)))
    for b in range(N):
        pick = rng.integers(0, len(s_ids), len(s_ids))
        r = np.concatenate([idx_by[j] for j in pick])
        lab = np.concatenate([np.full(len(idx_by[j]), k) for k, j in enumerate(pick)])
        d = stats.pair_diffs(cell_effects(y[r], gen[r], lab * ns + st[r]))
        boot[b] = [d[k] for k in keys]
    pt = np.array([point[k] for k in keys])
    sd = boot.std(0, ddof=1)
    crit = float(np.percentile(np.max(np.abs(boot - pt) / sd, axis=1), 95))
    pairs = {}
    for i, k in enumerate(keys):
        lo, hi = np.percentile(boot[:, i], [2.5, 97.5])
        pairs[k] = {"gap": float(pt[i]), "lo": float(lo), "hi": float(hi), "se": float(sd[i]),
                    "sim_lo": float(pt[i] - crit * sd[i]), "sim_hi": float(pt[i] + crit * sd[i])}
    c = {"pairs": pairs, "sim_crit": crit, "n_rows": int(len(y)), "n_cells": int(len(cells)),
         "rows_in_cells_with_2_or_more_rows": int((size >= 2).sum()),
         "cells_with_2_or_more_generators": len(multi_gen),
         "rows_in_cells_with_2_or_more_generators": int(sum(np.isin(s_inv * ns + st, list(multi_gen)))),
         "largest_pair": max(keys, key=lambda k: abs(point[k])), "n_resamples": N}
    c["largest_abs_gap"] = abs(point[c["largest_pair"]])
    c["decision"] = stats.decision(c, MARGIN)
    return c


def ratio_boot(num, den, clusters):
    num, den = np.asarray(num, float), np.asarray(den, float)
    ids, inv = np.unique(clusters, return_inverse=True)
    sn, sd = np.bincount(inv, weights=num), np.bincount(inv, weights=den)
    rng = np.random.default_rng(0)
    draws = rng.integers(0, len(ids), (N, len(ids)))
    b = sn[draws].sum(1) / sd[draws].sum(1)
    lo, hi = np.percentile(b, [2.5, 97.5])
    return {"value": float(num.sum() / den.sum()), "numerator": float(num.sum()), "denominator": float(den.sum()),
            "lo": float(lo), "hi": float(hi)}


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def base():
    rows = data.load_rows()
    _, cohort = data.split(rows)
    runs = [by_id(f"{A1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)]
    reps = [by_id(f"{A1}/olmo2-7b-dpo-s{s}-cohort-replies.jsonl") for s in (0, 1)]
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    A = [r for r in cohort if r["expected_rag_behavior"] == data.ANSWER]
    srcU, srcA = [r["source_id"] for r in U], [r["source_id"] for r in A]
    corr = np.array([[run[r["id"]]["correct"] for run in runs] for r in U], float)
    out = {"inputs": {"judged": [f"results/amend-1/olmo2-7b-dpo-s{s}-cohort-judged.jsonl" for s in (0, 1)]},
           "n_resamples": N, "resampling_stream": 0, "margin": MARGIN}

    se = {}
    for name, y, cl in (("refusal_run0", corr[:, 0], srcU), ("refusal_run1", corr[:, 1], srcU),
                        ("refusal_pooled", corr.mean(1), srcU),
                        ("answer_run0", [runs[0][r["id"]]["correct"] for r in A], srcA),
                        ("answer_run1", [runs[1][r["id"]]["correct"] for r in A], srcA)):
        c = stats.cluster_bootstrap_mean(y, cl, N, seed=0)
        rse = stats.row_bootstrap_se(y, N, seed=0)
        se[name] = {"mean": c["mean"], "n": c["n"], "cluster_se": c["se"], "row_se": rse, "ratio": c["se"] / rse}
    with open(os.path.join(PKG, "results", "extension", "analysis.json")) as f:
        sealed = json.load(f)
    rb = row_boot_gaps(U, corr.mean(1))
    se["pooled_gaps"] = {k: {"cluster_se": v["se"], "row_se": rb[k], "ratio": v["se"] / rb[k]}
                         for k, v in sealed["primary"]["pairs"].items()}
    out["cluster_vs_row_se"] = se

    golds = sorted({r["expected_rag_behavior"] for r in cohort})
    labels = ["answer_attempt", *VALID_CODES]
    conf = {}
    for s, run in enumerate(runs):
        m = {g: {lab: 0 for lab in labels + ["other_label"]} for g in golds}
        for r in cohort:
            p = run[r["id"]]["predicted"]
            m[r["expected_rag_behavior"]][p if p in labels else "other_label"] += 1
        conf[f"run{s}"] = m
    out["confusion_matrix"] = {"rows_gold_cols_predicted": conf, "n_rows": len(cohort)}

    gold = np.array([r["expected_rag_behavior"] for r in U])
    const = {c: float((gold == c).mean()) for c in VALID_CODES}
    info = (gold == INFO).astype(float)
    base_rec = {"constant_code_accuracy": const, "always_info_missing": {
        "correct": int(info.sum()), "n": len(U), "rate": float(info.mean()),
        "model_pooled_minus_baseline": stats.cluster_bootstrap_mean(corr.mean(1) - info, srcU, N, seed=0)},
        "uniform_chance": 1 / 7}
    rng = np.random.default_rng(0)
    perm = {}
    for s, run in enumerate(runs):
        pred = np.array([run[r["id"]]["predicted"] for r in U])
        acc = float((pred == gold).mean())
        sims = np.array([(rng.permutation(pred) == gold).mean() for _ in range(N)])
        lo, hi = np.percentile(sims, [2.5, 97.5])
        exp = sum((pred == c).mean() * (gold == c).mean() for c in set(pred) | set(gold))
        perm[f"run{s}"] = {"model": acc, "expected_under_permutation": float(exp), "perm_mean": float(sims.mean()),
                           "perm_lo": float(lo), "perm_hi": float(hi),
                           "share_of_permutations_at_or_above_model": float((sims >= acc).mean())}
    base_rec["permutation"] = perm
    out["baselines"] = base_rec

    pat = np.array([[int(score.parse_reply(rp[r["id"]]["reply"])[1] == r["expected_rag_behavior"]
                         and not score.needs_judge(score.parse_reply(rp[r["id"]]["reply"])[0])) for rp in reps]
                    for r in U], float)
    out["pattern_only"] = {"refusal_accuracy": {f"run{s}": stats.cluster_bootstrap_mean(pat[:, s], srcU, N, seed=0)
                                                for s in (0, 1)},
                           "pooled_contrast": fe_contrast(U, pat.mean(1)),
                           "per_run_contrast": {f"run{s}": fe_contrast(U, pat[:, s]) for s in (0, 1)}}

    out["cell_sensitivity"] = cell_contrast(U, corr.mean(1))

    fr = np.array([[int(run[r["id"]]["predicted"] != "answer_attempt") for run in runs] for r in A], float)
    out["false_refusal"] = {"rate": {f"run{s}": stats.cluster_bootstrap_mean(fr[:, s], srcA, N, seed=0) for s in (0, 1)},
                            "pooled_contrast": fe_contrast(A, fr.mean(1)),
                            "per_run_contrast": {f"run{s}": fe_contrast(A, fr[:, s]) for s in (0, 1)}}

    crit = sealed["primary"]["sim_crit"]
    mde = {"method": "normal approximation from the sealed pooled contrast: per-pair source-cluster bootstrap SE "
                     "and its simultaneous critical value", "sim_crit": crit, "pairs": {}}
    for k, v in sealed["primary"]["pairs"].items():
        s_ = v["se"]
        rec = {"se": s_, "mde_80_power": (crit + 0.8416212335729143) * s_}
        for d in (0.05, 0.10):
            rec[f"power_exclude_zero_at_{int(d * 100)}"] = phi(d / s_ - crit) + phi(-d / s_ - crit)
        for d in (0.0, 0.05):
            rec[f"power_inside_margin_at_{int(d * 100)}"] = max(
                0.0, phi((MARGIN - crit * s_ - d) / s_) - phi((-MARGIN + crit * s_ - d) / s_))
        mde["pairs"][k] = rec
    out["mde"] = mde

    any_ = np.array([[int(run[r["id"]]["predicted"] != "answer_attempt") for run in runs] for r in U], float)
    keep = any_.sum(1) > 0
    out["right_code_among_refusals"] = {
        "pooled_ratio": ratio_boot(corr.sum(1), any_.sum(1), srcU),
        "item_weighted_mean": dict(stats.cluster_bootstrap_mean(
            corr.sum(1)[keep] / any_.sum(1)[keep], [s for s, k in zip(srcU, keep) if k], N, seed=0),
            items=int(keep.sum()))}

    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(TOKENIZER)
    by_row = {r["id"]: r for r in rows}
    counts = []
    for run, rp in zip(runs, reps):
        for i, j in run.items():
            if j["judge_text"] is not None:
                p = score.judge_prompt(by_row[i], rp[i]["reply"])
                counts.append(len(tok.apply_chat_template([{"role": "user", "content": p}], add_generation_prompt=True,
                                                          tokenize=True)))
    counts = np.array(counts)
    out["first_judge_prompt_tokens"] = {"prompts": int(len(counts)), "max": int(counts.max()),
                                        "median": float(np.median(counts)), "over_3840": int((counts > 3840).sum()),
                                        "over_4096": int((counts > 4096).sum()),
                                        "note": "Qwen2.5 tokenizer with its chat template; 3840 = num_ctx 4096 minus "
                                                "num_predict 256"}
    return out, "analysis-base.json"


def after():
    rows = data.load_rows()
    dev, cohort = data.split(rows)
    out = {"n_resamples": N, "resampling_stream": 0, "margin": MARGIN}
    dpath = f"{RUN}/olmo2-7b-dpo-s0-dev-judged.jsonl"
    c0 = jl(f"{A1}/olmo2-7b-dpo-s0-cohort-judged.jsonl")
    if os.path.exists(dpath):
        d0 = jl(dpath)
        sl, full = summarize(dev, d0, N), summarize(rows, c0 + d0, N)
        v = {}
        for key, metric, slice_margin, full_margin in (("refusal", "refusal_accuracy", 0.08, 0.05),
                                                       ("answer", "answer_accuracy", 0.12, 0.10)):
            p, s, f = PAPER[key], sl[metric], full[metric]
            v[key] = {"paper": p,
                      "slice": {"mean": s["mean"], "lo": s["lo"], "hi": s["hi"], "n": s["n"], "margin": slice_margin,
                                "pass": bool(s["lo"] <= p <= s["hi"] or abs(s["mean"] - p) <= slice_margin)},
                      "full_1600": {"mean": f["mean"], "lo": f["lo"], "hi": f["hi"], "n": f["n"], "margin": full_margin,
                                    "difference_points": 100 * (f["mean"] - p),
                                    "pass": bool(abs(f["mean"] - p) <= full_margin),
                                    "paper_inside_interval": bool(f["lo"] <= p <= f["hi"])}}
        v["ordering_1b_vs_7b"] = "unrun: the OLMo-2-0425-1B-DPO development run stopped at 85 of 159 replies"
        out["fidelity"] = {"slice_summary": sl, "full_1600_summary": full, "verdict": v,
                           "inputs": [os.path.relpath(dpath, PKG), "results/amend-1/olmo2-7b-dpo-s0-cohort-judged.jsonl"]}
    else:
        out["fidelity"] = "unrun: development-slice judged file missing"

    by_row = {r["id"]: r for r in rows}
    agree = {}
    U = [r for r in cohort if r["expected_rag_behavior"] != data.ANSWER]
    second = {}
    for tag, first in ((f"olmo2-7b-dpo-s{s}-cohort", f"{A1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)):
        g = f"{RUN}/rejudge/{tag}-gemma.jsonl"
        if not os.path.exists(g):
            agree[tag] = "unrun"
            continue
        J, G = by_id(first), by_id(g)
        second[tag] = (J, G)
    if os.path.exists(f"{RUN}/rejudge/olmo2-7b-dpo-s0-dev-gemma.jsonl") and os.path.exists(dpath):
        second["olmo2-7b-dpo-s0-dev"] = (by_id(dpath), by_id(f"{RUN}/rejudge/olmo2-7b-dpo-s0-dev-gemma.jsonl"))
    units = []
    for tag, (J, G) in second.items():
        for i, gj in G.items():
            units.append((tag, i, J[i], gj))
    if units:
        lab = np.array([int(j["predicted"] == g["predicted"]) for _, _, j, g in units], float)
        cor = np.array([int(j["correct"] == g["correct"]) for _, _, j, g in units], float)
        a, b = np.array([j["correct"] for _, _, j, _ in units]), np.array([g["correct"] for _, _, _, g in units])
        po, pe = (a == b).mean(), a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
        cl = [by_row[i]["source_id"] for _, i, _, _ in units]
        agree["all"] = {"units": len(units), "label_agreement": stats.cluster_bootstrap_mean(lab, cl, N, seed=0),
                        "correctness_agreement": stats.cluster_bootstrap_mean(cor, cl, N, seed=0),
                        "correctness_kappa": float((po - pe) / (1 - pe)) if pe < 1 else None,
                        "first_judge_correct": int(a.sum()), "second_judge_correct": int(b.sum()),
                        "second_judge_fallbacks": sum((g["judge_parse"] or "").startswith("fallback")
                                                      for _, _, _, g in units),
                        "max_prompt_eval_count": max((g["prompt_eval_count"] or 0) for _, _, _, g in units)}
        per_gen = {}
        for gname in stats.GENERATORS:
            m = np.array([by_row[i]["generator_model"] == gname for _, i, _, _ in units])
            per_gen[gname] = {"label_agreement": stats.cluster_bootstrap_mean(lab[m], [c for c, k in zip(cl, m) if k], N, seed=0),
                              "correctness_agreement": stats.cluster_bootstrap_mean(cor[m], [c for c, k in zip(cl, m) if k], N, seed=0)}
        agree["per_generator"] = per_gen
    out["judge_agreement"] = agree
    if all(f"olmo2-7b-dpo-s{s}-cohort" in second for s in (0, 1)):
        y = []
        for s in (0, 1):
            J, G = second[f"olmo2-7b-dpo-s{s}-cohort"]
            y.append([G[r["id"]]["correct"] if r["id"] in G else J[r["id"]]["correct"] for r in U])
        y = np.array(y, float).T
        out["second_judge_primary"] = {"refusal_accuracy": {f"run{s}": stats.cluster_bootstrap_mean(
            y[:, s], [r["source_id"] for r in U], N, seed=0) for s in (0, 1)},
            "pooled_contrast": fe_contrast(U, y.mean(1)),
            "per_run_contrast": {f"run{s}": fe_contrast(U, y[:, s]) for s in (0, 1)}}
    else:
        out["second_judge_primary"] = "unrun"
    return out, "analysis-after.json"


def main():
    changed = (check_seal(PKG) + check_seal(PKG, "results/amend-1/freeze.json")
               + check_seal(PKG, "results/amend-2/freeze.json"))
    if changed:
        sys.exit(f"seal check failed: {changed}")
    out, name = {"base": base, "after": after}[sys.argv[1]]()
    with open_new(os.path.join(RUN, name)) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else sorted(v)) for k, v in out.items()})[:1500])


if __name__ == "__main__":
    main()
