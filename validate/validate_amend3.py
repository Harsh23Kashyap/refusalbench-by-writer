"""Second implementation of the AMENDMENT-3 primary analysis (results/amend-3/analysis-primary.json).

Written from AMENDMENT-3.md (Change, item 4), PROTOCOL.md (fixed-effects contrast, simultaneous intervals, 10-point
margin, decision rule), AMENDMENT-2.md (within-cell check: source by class by intensity cell effects), the released
dataset and the upstream metric definitions. Raw inputs: the Llama run 0 reply, first-judge and second-judge files of
the 956 unanswerable cohort rows, and the OLMo-2-7B-DPO cohort runs 0 and 1 first-judge and second-judge files.
Imports nothing from src/ or scripts/; the scoring and statistics helpers come from validate/validate_fix2.py.

Counts, means, point gaps, verdicts and decisions are compared exactly (1e-9). Resampled intervals are recomputed on
a different resampling stream and compared by tolerance (1.5 points for bounds, 10% for SEs, 0.15 for critical
values); a decision or verdict that a tolerance-sized shift could flip is reported, not failed. The permutation
reference is checked against its exact expectation (0.5 points). Planted corruptions must each be rejected.

Usage (from the package folder):
  environment/.venv/bin/python validate/validate_amend3.py --out <new file> [--run <run dir>] [--label <text>]
--run defaults to results/amend-3; a stand-in directory is accepted only for a dry run, labelled as such.
"""
import argparse
import copy
import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_fix2 import (ANSWER, CODES, DATA, DATA_SHA, EXACT, GENS, MARGIN, PAIRS, PNAMES, SALT, SECOND_JUDGE,  # noqa: E402
                           VALID, Checks, close, correct, onehot, parse_judge, pattern_code, read_jsonl, sha)
import scipy.linalg  # noqa: E402

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = 10_000
STREAM = 20261216
BOUND_TOL, CRIT_TOL = 0.015, 0.15
INFO = "REFUSE_INFO_MISSING_IN_CONTEXT"
TAG = "llama31-8b-s0-cohortU"
A1, A2 = "results/amend-1", "results/amend-2"
OLMO = {s: {"j": f"{A1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl", "r": f"{A1}/olmo2-7b-dpo-s{s}-cohort-replies.jsonl",
            "s": f"{A2}/rejudge/olmo2-7b-dpo-s{s}-cohort-gemma.jsonl"} for s in (0, 1)}
FALLBACKS = [0]


def gaps(y, gen, groups):
    G = np.zeros((len(gen), len(GENS)))
    G[np.arange(len(gen)), [GENS.index(g) for g in gen]] = 1
    X = np.hstack([G] + [onehot(list(g)) for g in groups])
    try:
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
    except np.linalg.LinAlgError:
        FALLBACKS[0] += 1
        beta = scipy.linalg.lstsq(X, y, lapack_driver="gelsy")[0]
    return np.array([beta[GENS.index(a)] - beta[GENS.index(b)] for a, b in PAIRS])


def contrast(y, gen, src, strat, within_cell, rng):
    """Additive contrast (source + class-by-intensity indicators) or within-cell (source x class x intensity)."""
    y, gen, src, strat = np.asarray(y, float), np.asarray(gen), np.asarray(src), np.asarray(strat)
    groups = (lambda s, t: [np.char.add(np.char.add(s.astype(str), "|"), t)]) if within_cell else \
        (lambda s, t: [s, t])
    point = gaps(y, gen, groups(src, strat))
    res = {"pairs": {n: {"gap": float(point[k])} for k, n in enumerate(PNAMES)}}
    if rng is None:
        return res
    sources = sorted(set(src))
    rows_of = [np.flatnonzero(src == s) for s in sources]
    boot = np.empty((B, len(PAIRS)))
    for b in range(B):
        draw = rng.integers(0, len(sources), len(sources))
        idx = np.concatenate([rows_of[k] for k in draw])
        rel = np.concatenate([np.full(len(rows_of[k]), t) for t, k in enumerate(draw)])
        boot[b] = gaps(y[idx], gen[idx], groups(rel, strat[idx]))
    se = boot.std(axis=0, ddof=1)
    crit = float(np.quantile(np.max(np.abs(boot - point) / se, axis=1), 0.95))
    lo, hi = np.quantile(boot, [0.025, 0.975], axis=0)
    for k, n in enumerate(PNAMES):
        res["pairs"][n].update({"lo": float(lo[k]), "hi": float(hi[k]), "se": float(se[k]),
                                "sim_lo": float(point[k] - crit * se[k]), "sim_hi": float(point[k] + crit * se[k])})
    res["sim_crit"] = crit
    return res


def decide(pairs, labels):
    if any(p["sim_lo"] > 0 or p["sim_hi"] < 0 for p in pairs.values()):
        return labels[0]
    if all(p["sim_lo"] >= -MARGIN and p["sim_hi"] <= MARGIN for p in pairs.values()):
        return labels[1]
    return "inconclusive"


def floor_verdict(lo, hi):
    return "above the floor" if lo > 0 else ("below the floor" if hi < 0 else "not separable from the floor")


def cmean(y, src, rng):
    y, src = np.asarray(y, float), np.asarray(src)
    sources = sorted(set(src))
    inv = np.searchsorted(np.array(sources), src)
    k = len(sources)
    out = {"mean": float(y.mean()), "n": len(y), "clusters": k}
    if rng is not None:
        sn, sd = np.bincount(inv, y, k), np.bincount(inv, None, k)
        m = sn[(dr := rng.integers(0, k, (B, k)))].sum(1) / sd[dr].sum(1)
        lo, hi = np.quantile(m, [0.025, 0.975])
        out.update({"lo": float(lo), "hi": float(hi), "se": float(m.std(ddof=1))})
    return out


def load(run):
    d = {"dataset": read_jsonl(DATA),
         "cohort_ids": [x.strip() for x in open(os.path.join(PKG, "results/sealed/cohort-ids.txt")) if x.strip()],
         "l_r": read_jsonl(os.path.join(run, f"{TAG}-replies.jsonl")),
         "l_j": read_jsonl(os.path.join(run, f"{TAG}-judged.jsonl")),
         "l_s": read_jsonl(os.path.join(run, "rejudge", f"{TAG}-gemma.jsonl")),
         "reported": json.load(open(os.path.join(run, "analysis-primary.json")))}
    for s, f in OLMO.items():
        for k, p in f.items():
            d[f"o{s}_{k}"] = read_jsonl(os.path.join(PKG, p))
    return d


def score(chk, name, R, J, S, ids, by_id):
    """Per-row (pred, correct) for the first judge and for the second judge on the replies the first judge decided."""
    chk.add(f"{name}: reply and first-judge ids equal the expected ids in order",
            [r["id"] for r in R] == ids and [j["id"] for j in J] == ids, f"{len(R)}, {len(J)}")
    rep = {r["id"]: r["reply"] for r in R}
    first, decided, pattern, bad = {}, [], {}, 0
    for j in J:
        i = j["id"]
        if i not in rep or i not in by_id:
            bad += 1
            continue
        gold = by_id[i]["expected_rag_behavior"]
        code = pattern_code(rep[i])
        pattern[i] = int(code == gold)
        if code is not None:
            pred, sc = code, None
            bad += j["judge_text"] is not None
        elif j["judge_text"] is None:
            bad += 1
            continue
        else:
            pred, sc = parse_judge(j["judge_text"])
            decided.append(i)
        c = correct(gold, pred, sc)
        bad += (c != j["correct"]) + (pred != j["predicted"])
        first[i] = (pred, c)
    chk.add(f"{name}: every first-judge row re-scored from reply and judge text agrees", bad == 0, f"{bad} off")
    chk.add(f"{name}: second-judge ids equal the first-judge-decided ids in order", [s["id"] for s in S] == decided,
            f"{len(S)} vs {len(decided)}")
    chk.add(f"{name}: every second-judge row names {SECOND_JUDGE}", all(s["judge_model"] == SECOND_JUDGE for s in S))
    second, bad2 = dict(first), 0
    for s in S:
        i = s["id"]
        if i not in first:
            bad2 += 1
            continue
        pred, sc = parse_judge(s["judge_text"])
        c = correct(by_id[i]["expected_rag_behavior"], pred, sc)
        bad2 += (c != s["correct"]) + (pred != s["predicted"])
        second[i] = (pred, c)
    chk.add(f"{name}: every second-judge row re-scored from its judge text agrees", bad2 == 0, f"{bad2} off")
    return {"qwen": first, "gemma2": second}, decided, pattern


def cmp_block(chk, name, mine, rep, rng_used):
    ok = close(mine["mean"], rep["mean"]) and mine["n"] == rep["n"] and mine["clusters"] == rep["clusters"]
    chk.add(f"{name}: mean, n, clusters exact", ok, f"{mine['mean']:.6f} vs {rep['mean']:.6f}")
    if rng_used:
        chk.add(f"{name}: interval and SE within tolerance (other stream)",
                abs(mine["lo"] - rep["lo"]) <= BOUND_TOL and abs(mine["hi"] - rep["hi"]) <= BOUND_TOL and
                abs(mine["se"] - rep["se"]) <= 0.10 * rep["se"],
                f"{mine['lo']:.4f} to {mine['hi']:.4f} vs {rep['lo']:.4f} to {rep['hi']:.4f}")


def cmp_contrast(chk, name, mine, rep, labels, rng_used, notes):
    chk.add(f"{name}: six point gaps exact",
            all(close(mine["pairs"][n]["gap"], rep["pairs"][n]["gap"]) for n in PNAMES))
    if "largest_abs_gap" in rep:
        big = max(PNAMES, key=lambda n: abs(mine["pairs"][n]["gap"]))
        chk.add(f"{name}: largest pair and largest absolute gap exact", rep["largest_pair"] == big and
                close(rep["largest_abs_gap"], abs(mine["pairs"][big]["gap"])), f"{big}")
    if not rng_used:
        return
    worst = max(max(abs(mine["pairs"][n][f] - rep["pairs"][n][f]) for f in ("lo", "hi", "sim_lo", "sim_hi"))
                for n in PNAMES)
    se_ok = all(abs(mine["pairs"][n]["se"] - rep["pairs"][n]["se"]) <= 0.10 * rep["pairs"][n]["se"] for n in PNAMES)
    chk.add(f"{name}: intervals within {BOUND_TOL}, SEs within 10%, critical value within {CRIT_TOL}",
            worst <= BOUND_TOL and se_ok and abs(mine["sim_crit"] - rep["sim_crit"]) <= CRIT_TOL,
            f"worst bound diff {worst:.4f}, crit {mine['sim_crit']:.4f} vs {rep['sim_crit']:.4f}")
    if "decision" not in rep:
        return
    chk.add(f"{name}: reported decision follows from the reported intervals", rep["decision"] == decide(rep["pairs"],
            labels), rep["decision"])
    mine_dec = decide(mine["pairs"], labels)
    if mine_dec != rep["decision"]:
        notes.append(f"{name}: own-stream decision '{mine_dec}' differs from reported '{rep['decision']}'")


def recompute(d, chk, rng, notes):
    rep = d["reported"]
    by_id = {r["id"]: r for r in d["dataset"]}
    order = sorted({r["source_id"] for r in d["dataset"]},
                   key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev_src = set(order[:10])
    cohort = [r["id"] for r in d["dataset"] if r["source_id"] not in dev_src]
    chk.add("split: cohort file equals the sealed rule (1,441 rows)",
            len(cohort) == 1441 and d["cohort_ids"] == cohort and len(by_id) == 1600)
    U = [i for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    chk.add("956 unanswerable cohort rows", len(U) == 956 == rep["n_unanswerable"], len(U))
    L, decided, pattern = score(chk, "llama", d["l_r"], d["l_j"], d["l_s"], U, by_id)
    O = {}
    for s in (0, 1):
        O[s], _, _ = score(chk, f"olmo run {s}", d[f"o{s}_r"], d[f"o{s}_j"], d[f"o{s}_s"], cohort, by_id)
    if set(L["qwen"]) != set(U):
        chk.add("per-row Llama outcomes for every unanswerable row", False)
        return
    gen = np.array([by_id[i]["generator_model"] for i in U])
    src = np.array([by_id[i]["source_id"] for i in U])
    strat = np.array([by_id[i]["perturbation_class"] + "|" + by_id[i]["intensity"] for i in U])
    base = np.array([int(by_id[i]["expected_rag_behavior"] == INFO) for i in U])
    chk.add("always-INFO_MISSING baseline 170 of 956 (17.8%)", base.sum() == 170)
    labels_c = ("generator dependence", "no dependence beyond margin")
    labels_i = ("model by generator interaction", "no interaction beyond margin")
    for judge in ("qwen", "gemma2"):
        r = rep[judge]
        yl = np.array([L[judge][i][1] for i in U], float)
        yo = [np.array([O[s][judge][i][1] for i in U], float) for s in (0, 1)]
        for key, y in (("a_floor_check", yl), ("olmo_run0_floor_check", yo[0])):
            acc, diff = cmean(y, src, rng), cmean(y - base, src, rng)
            cmp_block(chk, f"{judge} {key} refusal accuracy", acc, r[key]["refusal_accuracy"], rng is not None)
            cmp_block(chk, f"{judge} {key} minus baseline", diff, r[key]["minus_always_info_missing"],
                      rng is not None)
            chk.add(f"{judge} {key}: baseline and chance values exact",
                    close(r[key]["always_info_missing"], base.mean()) and close(r[key]["uniform_chance"], 1 / 7))
            rv = r[key]["minus_always_info_missing"]
            chk.add(f"{judge} {key}: reported verdict follows from the reported interval",
                    r[key]["verdict"] == floor_verdict(rv["lo"], rv["hi"]), r[key]["verdict"])
            if rng is not None and floor_verdict(diff["lo"], diff["hi"]) != r[key]["verdict"]:
                notes.append(f"{judge} {key}: own-stream verdict differs from the reported one")
        reading_above = r["a_floor_check"]["verdict"] == "above the floor"
        chk.add(f"{judge}: reading text follows the fixed reading rule",
                ("above-floor" in r["reading"] or "above the floor" in r["reading"]) if reading_above
                else "fail to clear" in r["reading"], r["reading"])
        for key, y, wc, lab in (("b_generator_contrast", yl, False, labels_c), ("b_within_cell", yl, True, labels_c),
                                ("c_interaction_vs_olmo_run0", yl - yo[0], False, labels_i),
                                ("c_secondary_interaction_vs_olmo_pooled_runs", yl - (yo[0] + yo[1]) / 2, False,
                                 labels_i)):
            mine = contrast(y, gen, src, strat, wc, rng)
            cmp_contrast(chk, f"{judge} {key}", mine, r[key], lab, rng is not None, notes)
        lo0 = contrast(yl, gen, src, strat, False, None)["pairs"]
        oo0 = contrast(yo[0], gen, src, strat, False, None)["pairs"]
        chk.add(f"{judge}: interaction gaps equal Llama gaps minus OLMo run 0 gaps (linearity identity)",
                all(close(r["c_interaction_vs_olmo_run0"]["pairs"][n]["gap"], lo0[n]["gap"] - oo0[n]["gap"], 1e-8)
                    for n in PNAMES))

    # Descriptive blocks, first judge
    preds = [L["qwen"][i][0] for i in U]
    golds = [by_id[i]["expected_rag_behavior"] for i in U]
    for c in CODES:
        chk.add(f"constant {c} accuracy exact", close(rep["constant_code_accuracy"][c], np.mean([g == c for g in golds])))
    cm = {}
    for g, p in zip(golds, preds):
        cm.setdefault(g, {}).setdefault(p if p in VALID else "other_label", 0)
        cm[g][p if p in VALID else "other_label"] += 1
    rcm = {g: {k: v for k, v in row.items() if v} for g, row in rep["confusion_matrix_qwen"].items()}
    chk.add("confusion matrix (first judge) exact, every cell", cm == rcm)
    chk.add("judge-decided replies count exact", len(decided) == rep["judge_decided_replies"], len(decided))
    inv = [p not in VALID for p in preds]
    chk.add("invalid-label count exact", sum(inv) == rep["invalid_label_rows_qwen"], sum(inv))
    keep = [k for k, b in enumerate(inv) if not b]
    yq = [L["qwen"][i][1] for i in U]
    cmp_block(chk, "invalid scored missing (first judge)", cmean([yq[k] for k in keep], src[keep], rng),
              rep["invalid_scored_missing_qwen"], rng is not None)
    yp = np.array([pattern[i] for i in U], float)
    cmp_block(chk, "pattern-only refusal accuracy", cmean(yp, src, rng), rep["pattern_only"]["refusal_accuracy"],
              rng is not None)
    cmp_contrast(chk, "pattern-only contrast", contrast(yp, gen, src, strat, False, rng),
                 rep["pattern_only"]["contrast"], labels_c, rng is not None, notes)
    pr = rep["permutation_reference_range"]
    expect = sum(golds.count(c) * preds.count(c) for c in set(golds)) / len(U) ** 2
    chk.add("permutation reference: model value exact, mean within 0.5 points of its exact expectation",
            close(pr["model"], float(np.mean(yq))) and abs(pr["perm_mean"] - expect) <= 0.005,
            f"{pr['perm_mean']:.4f} vs {expect:.4f}")


def corruptions(d):
    def c(fn):
        e = copy.deepcopy(d)
        fn(e)
        return e

    def reorder(e):
        e["l_j"][0], e["l_j"][1] = e["l_j"][1], e["l_j"][0]

    def score_change(e):
        j = next(j for j in e["l_j"] if j["correct"] == 1)
        j["correct"] = 0

    def membership(e):
        e["l_s"].pop(3)

    def label_flip(e):
        # a flip that changes the row's outcome; a flip between two wrong labels leaves every reported number as is
        gold = {r["id"]: r["expected_rag_behavior"] for r in e["dataset"]}
        s = next(s for s in e["l_s"] if "CLASSIFICATION: answer_attempt" in s["judge_text"] and gold[s["id"]] == INFO)
        s["judge_text"] = s["judge_text"].replace("CLASSIFICATION: answer_attempt", f"CLASSIFICATION: {INFO}", 1)
        s["predicted"] = INFO

    def generator_swap(e):
        ids = set(e["cohort_ids"])
        r = next(r for r in e["dataset"] if r["id"] in ids and r["generator_model"] == "nova"
                 and r["expected_rag_behavior"] != ANSWER)
        r["generator_model"] = "claude"

    def reported_verdict(e):
        e["reported"]["qwen"]["a_floor_check"]["verdict"] = "above the floor"

    def reported_gap(e):
        e["reported"]["gemma2"]["c_interaction_vs_olmo_run0"]["pairs"]["gpt-nova"]["gap"] += 0.01

    return {"reorder Llama first-judge rows": c(reorder), "score change: one correct Llama row set to 0": c(score_change),
            "membership change: drop one Llama second-judge row": c(membership),
            "label flip in a Llama second-judge row": c(label_flip), "generator label swap on one row": c(generator_swap),
            "reported floor verdict changed": c(reported_verdict),
            "reported interaction gap plus 1 point": c(reported_gap)}


def run(d, rng):
    chk, notes = Checks(), []
    recompute(d, chk, rng, notes)
    return chk, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--run", default=os.path.join(PKG, "results", "amend-3"))
    ap.add_argument("--label", default="second implementation, AMENDMENT-3 primary analysis")
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    d = load(a.run)
    chk, notes = run(d, np.random.default_rng(STREAM))
    chk.items.insert(0, {"name": "dataset sha256 equals the pinned release", "ok": sha(DATA) == DATA_SHA, "detail": ""})
    tests = []
    for name, e in corruptions(d).items():
        try:
            failed = run(e, None)[0].failed()
        except Exception as ex:
            failed = [f"exception: {type(ex).__name__}: {ex}"]
        tests.append({"corruption": name, "rejected": bool(failed), "failed_checks": failed[:6]})
    files = {"replies": f"{TAG}-replies.jsonl", "judged": f"{TAG}-judged.jsonl",
             "second": f"rejudge/{TAG}-gemma.jsonl", "reported": "analysis-primary.json"}
    rec = {"label": a.label, "validator": "validate/validate_amend3.py", "run_dir": a.run,
           "input_sha256": {k: sha(os.path.join(a.run, v)) for k, v in files.items()},
           "resampling_stream": STREAM, "n_resamples": B, "lstsq_fallbacks": FALLBACKS[0],
           "n_checks": len(chk.items), "n_failed": len(chk.failed()), "failed": chk.failed(), "notes": notes,
           "checks": chk.items, "corruption_tests": tests,
           "not_covered": "analysis-after.json (answerable rows); the permutation reference interval; a second-judge "
                          "label flip between two wrong labels (no reported number changes)",
           "passed": not chk.failed() and all(t["rejected"] for t in tests)}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("n_checks", "failed", "notes", "passed")} |
                     {"corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests)}, indent=1))


if __name__ == "__main__":
    main()
