"""Second implementation of AMENDMENT-4 items 1 and 2 (results/amend-4/decomposition.json and zero-compute.json).

Written from AMENDMENT-4.md (Change, items 1 and 2), PROTOCOL.md (cohort, source clusters), the released dataset and
the upstream metric definitions (exact-code refusal accuracy; missed refusal = answer_attempt on an unanswerable item).
Raw inputs: the OLMo-2-7B-DPO cohort runs 0 and 1 and the Llama-3.1-8B-Instruct run 0 reply, first-judge and
second-judge files. Imports nothing from src/ or scripts/; parsing and scoring helpers come from the earlier
validators validate/validate_fix2.py and validate/validate_amend3.py.

Definitions used here: refused = predicted type is one of the 7 released codes; R = refused / rows; C = correct /
refused; A = correct / rows = R x C. K_best = the largest share of refused rows whose gold is one code (re-chosen in
every resample); K_info = share of refused rows whose gold is REFUSE_INFO_MISSING_IN_CONTEXT. Pooled runs resample
sources with both runs of a source together.

Counts, means, point differences, chosen codes and verdict rules are compared exactly (1e-9). Resampled values are
recomputed on a different resampling stream and compared by tolerance (1.5 points for bounds, 10% for SEs, 0.15 for
the cluster over row SE ratio, 0.03 for the share of draws whose best code differs). A verdict that differs on the
other stream is reported as a note, not a failure. Planted corruptions must each be rejected.

Usage (from the package folder):
  environment/.venv/bin/python validate/validate_amend4.py --out <new file> [--run <run dir>] [--label <text>]
"""
import argparse
import copy
import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_fix2 import ANSWER, CODES, DATA, DATA_SHA, SALT, VALID, Checks, close, read_jsonl, sha  # noqa: E402
from validate_amend3 import OLMO, TAG, score  # noqa: E402

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = 10_000
STREAM = 20261217  # differs from the producer's stream 0 and from every earlier validator
BOUND_TOL, SE_TOL, RATIO_TOL, DIFF_TOL = 0.015, 0.10, 0.15, 0.03
INFO = "REFUSE_INFO_MISSING_IN_CONTEXT"
A3 = "results/amend-3"
PRIMARY = ["olmo2_7b_dpo_run0|qwen", "llama31_8b_run0|qwen"]
PAPER = {"1B": 0.051, "32B": 0.193}
JUDGES = ("qwen", "gemma2")


def verdict(lo, hi):
    if lo > 0:
        return "codes beat the best constant on the refused rows"
    if hi < 0:
        return "codes below the best constant on the refused rows"
    return "not separable"


def load(run):
    d = {"dataset": read_jsonl(DATA),
         "cohort_ids": [x.strip() for x in open(os.path.join(PKG, "results/sealed/cohort-ids.txt")) if x.strip()],
         "l_r": read_jsonl(os.path.join(PKG, A3, f"{TAG}-replies.jsonl")),
         "l_j": read_jsonl(os.path.join(PKG, A3, f"{TAG}-judged.jsonl")),
         "l_s": read_jsonl(os.path.join(PKG, A3, "rejudge", f"{TAG}-gemma.jsonl")),
         "decomp": json.load(open(os.path.join(run, "decomposition.json"))),
         "zero": json.load(open(os.path.join(run, "zero-compute.json")))}
    for s, f in OLMO.items():
        for k, p in f.items():
            d[f"o{s}_{k}"] = read_jsonl(os.path.join(PKG, p))
    return d


def decompose(pred, corr, gold, src, rng):
    """Point values and, with rng, source-cluster and row bootstrap summaries for one row set."""
    pred, corr, gold, src = np.asarray(pred), np.asarray(corr, float), np.asarray(gold), np.asarray(src)
    refused = np.isin(pred, CODES).astype(float)
    n, nref, ncor = len(pred), refused.sum(), corr.sum()
    G = np.stack([(gold == c) * refused for c in CODES], axis=1)  # refused rows by gold code
    shares = G.sum(0) / nref
    best = int(np.argmax(shares))
    out = {"rows": n, "sources": len(set(src)), "correct": int(ncor), "refused": int(nref),
           "correct_without_refusal": int((corr * (1 - refused)).sum()),
           "A": ncor / n, "R": nref / n, "C": ncor / nref, "shares": dict(zip(CODES, shares.tolist())),
           "best_code": CODES[best], "best_share": float(shares[best]), "K_info": float(shares[CODES.index(INFO)])}
    out["identity"] = out["A"] - out["R"] * out["C"]
    out["C_minus_K_best"] = out["C"] - out["best_share"]
    out["C_minus_K_info"] = out["C"] - out["K_info"]
    out["A_minus_RK"] = out["A"] - out["R"] * out["best_share"]
    if rng is None:
        return out
    sources = sorted(set(src))
    inv = np.searchsorted(np.array(sources), src)
    k = len(sources)
    sn, sr, sc = (np.bincount(inv, w, k) for w in (None, refused, corr))
    sg = np.stack([np.bincount(inv, G[:, j], k) for j in range(len(CODES))], axis=1)
    dr = rng.integers(0, k, (B, k))
    bn, br, bc = sn[dr].sum(1), sr[dr].sum(1), sc[dr].sum(1)
    bg = sg[dr].sum(1)  # (B, codes)
    bk = bg.max(1) / br
    draws = {"A": bc / bn, "R": br / bn, "C": bc / br, "K_best": bk, "C_minus_K_best": bc / br - bk,
             "C_minus_K_info": bc / br - bg[:, CODES.index(INFO)] / br, "A_minus_RK": (bc - bg.max(1)) / bn}
    for key, v in draws.items():
        lo, hi = np.quantile(v, [0.025, 0.975])
        out[f"{key}_lo"], out[f"{key}_hi"] = float(lo), float(hi)
    out["cluster_se"] = float(draws["C"].std(ddof=1))
    out["differs"] = float(np.mean(bg.argmax(1) != best))
    ri = rng.integers(0, n, (B, n))
    out["row_se"] = float((corr[ri].sum(1) / refused[ri].sum(1)).std(ddof=1))
    return out


def rows_for(by_id, U, outcome):
    pred = [outcome[i][0] for i in U]
    corr = [outcome[i][1] for i in U]
    gold = [by_id[i]["expected_rag_behavior"] for i in U]
    src = [by_id[i]["source_id"] for i in U]
    return pred, corr, gold, src


def cmp_row(chk, key, m, r, rng_used, notes):
    exact = (m["rows"] == r["rows"] and m["sources"] == r["sources"] and m["correct"] == r["correct"] and
             m["refused"] == r["refused"] and m["correct_without_refusal"] == r["correct_without_refusal"] == 0)
    chk.add(f"{key}: rows, sources, correct, refused exact; no correct row without a refusal", exact,
            f"{m['correct']} of {m['refused']} refused, {m['rows']} rows")
    pts = [(m["A"], r["A_exact_code_accuracy"]["mean"]), (m["R"], r["R_refusal_rate"]["mean"]),
           (m["C"], r["C_code_accuracy_given_refusal"]["mean"]), (m["best_share"], r["K_best_constant_on_refused"]["share"]),
           (m["C_minus_K_best"], r["C_minus_K_best"]["mean"]), (m["C_minus_K_info"], r["C_minus_K_info"]["mean"]),
           (m["K_info"], r["C_minus_K_info"]["K_info_share"]), (m["A_minus_RK"], r["A_minus_R_times_K_best"]["mean"]),
           (1 - m["R"], -r["R_refusal_rate"]["minus_always_refuse"])]
    chk.add(f"{key}: A, R, C, K_best, K_info and the three differences exact", all(close(a, b) for a, b in pts),
            f"C {m['C']:.6f} vs {r['C_code_accuracy_given_refusal']['mean']:.6f}")
    chk.add(f"{key}: best constant code at the point exact", m["best_code"] == r["K_best_constant_on_refused"]["code_at_point"],
            m["best_code"])
    chk.add(f"{key}: refused-row gold shares exact for all 7 codes",
            all(close(m["shares"][c], r["refused_gold_shares"][c]) for c in CODES))
    chk.add(f"{key}: identity A = R x C holds in the recompute and the report (1e-12)",
            abs(m["identity"]) <= 1e-12 and abs(r["identity_A_minus_R_times_C"]) <= 1e-12)
    rv = r["C_minus_K_best"]
    chk.add(f"{key}: reported verdict follows from the reported interval", rv["verdict"] == verdict(rv["lo"], rv["hi"]),
            rv["verdict"])
    if not rng_used:
        return
    pairs = [("A", r["A_exact_code_accuracy"]), ("R", r["R_refusal_rate"]), ("C", r["C_code_accuracy_given_refusal"]),
             ("K_best", r["K_best_constant_on_refused"]), ("C_minus_K_best", r["C_minus_K_best"]),
             ("C_minus_K_info", r["C_minus_K_info"]), ("A_minus_RK", r["A_minus_R_times_K_best"])]
    worst = max(max(abs(m[f"{k}_lo"] - rr["lo"]), abs(m[f"{k}_hi"] - rr["hi"])) for k, rr in pairs)
    chk.add(f"{key}: seven intervals within {BOUND_TOL} (other stream)", worst <= BOUND_TOL,
            f"worst bound diff {worst:.4f}; C minus K_best {m['C_minus_K_best_lo']:.4f} to "
            f"{m['C_minus_K_best_hi']:.4f} vs {rv['lo']:.4f} to {rv['hi']:.4f}")
    rc = r["C_code_accuracy_given_refusal"]
    ratio = m["cluster_se"] / m["row_se"]
    chk.add(f"{key}: cluster and row SE of C within 10%, ratio within {RATIO_TOL}",
            abs(m["cluster_se"] - rc["cluster_se"]) <= SE_TOL * rc["cluster_se"] and
            abs(m["row_se"] - rc["row_se"]) <= SE_TOL * rc["row_se"] and
            abs(ratio - rc["cluster_over_row_se"]) <= RATIO_TOL and
            close(rc["cluster_over_row_se"], rc["cluster_se"] / rc["row_se"], 1e-9),
            f"ratio {ratio:.3f} vs {rc['cluster_over_row_se']:.3f}")
    rk = r["K_best_constant_on_refused"]["draws_where_code_differs"]
    chk.add(f"{key}: share of draws whose best code differs within {DIFF_TOL}", abs(m["differs"] - rk) <= DIFF_TOL,
            f"{m['differs']:.4f} vs {rk:.4f}")
    mine = verdict(m["C_minus_K_best_lo"], m["C_minus_K_best_hi"])
    if mine != rv["verdict"]:
        notes.append(f"{key}: own-stream verdict '{mine}' ({m['C_minus_K_best_lo']:.4f} to "
                     f"{m['C_minus_K_best_hi']:.4f}) differs from reported '{rv['verdict']}'")


def constant_table(golds):
    n = len(golds)
    codes = {c: {"correct": sum(g == c for g in golds), "rate": sum(g == c for g in golds) / n} for c in CODES}
    top = max(v["correct"] for v in codes.values())
    ties = [c for c in CODES if codes[c]["correct"] == top]
    return {"n": n, "codes": codes, "best_code": ties[0], "best_rate": top / n, "ties_at_best": ties}


def zero_compute(chk, d, by_id, U, all_u, outcomes):
    z = d["zero"]
    tabs = {"all_1064": constant_table([by_id[i]["expected_rag_behavior"] for i in all_u]),
            "cohort_956": constant_table([by_id[i]["expected_rag_behavior"] for i in U])}
    for name, t in tabs.items():
        rt = z["constant_table"][name]
        ok = (t["n"] == rt["n"] and t["best_code"] == rt["best_code"] and close(t["best_rate"], rt["best_rate"]) and
              t["ties_at_best"] == rt["ties_at_best"] and
              all(t["codes"][c]["correct"] == rt["codes"][c]["correct"] and close(t["codes"][c]["rate"], rt["codes"][c]["rate"])
                  for c in CODES))
        chk.add(f"constant table {name}: every code count and rate, best code and ties exact", ok,
                f"{t['best_code']} {t['codes'][t['best_code']]['correct']} of {t['n']}")
        for lab, p in PAPER.items():
            rp = z["paper_range_vs_constants"][name][lab]
            chk.add(f"paper {lab} {p:.1%} against the constants on {name} exact (1e-5 points)",
                    rp["paper"] == p and abs(rp["minus_best_constant_points"] - 100 * (p - t["best_rate"])) <= 1e-5 and
                    abs(rp["minus_uniform_points"] - 100 * (p - 1 / 7)) <= 1e-5,
                    f"{100 * (p - t['best_rate']):.4f}")
    chk.add("uniform code value is 1/7", close(z["uniform_code"], 1 / 7))
    chk.add("population block lists the six checkpoint, run and judge rows", sorted(z["population"]) == sorted(outcomes))
    for key, out in outcomes.items():
        rp = z["population"].get(key)
        if rp is None:
            continue
        preds = [out[i][0] for i in U]
        miss = sum(p == "answer_attempt" for p in preds)
        chk.add(f"{key}: missed refusals on the 956 cohort rows exact", rp["mrr_cohort_956"]["count"] == miss and
                rp["mrr_cohort_956"]["n"] == len(U) and close(rp["mrr_cohort_956"]["rate"], miss / len(U)),
                f"{miss} of {len(U)}")
        inv = [p not in VALID for p in preds]
        keep = [i for i, b in zip(U, inv) if not b]
        acc = sum(out[i][1] for i in keep) / len(keep)
        t = constant_table([by_id[i]["expected_rag_behavior"] for i in keep])
        ri = rp["invalid_scored_missing"]
        chk.add(f"{key}: invalid-label rows, reduced denominator, accuracy and best constant on the same rows exact",
                rp["invalid_label_rows"] == sum(inv) and ri["n"] == len(keep) and close(ri["accuracy"], acc) and
                close(ri["best_constant_on_same_rows"], t["best_rate"]) and ri["best_constant_code"] == t["best_code"] and
                close(ri["minus_best_constant_points"], 100 * (acc - t["best_rate"]), 1e-7),
                f"{sum(inv)} invalid, {acc:.4f} vs {t['best_rate']:.4f} on {len(keep)}")


def recompute(d, chk, rng, notes):
    by_id = {r["id"]: r for r in d["dataset"]}
    order = sorted({r["source_id"] for r in d["dataset"]}, key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev_src = set(order[:10])
    cohort = [r["id"] for r in d["dataset"] if r["source_id"] not in dev_src]
    chk.add("split: cohort file equals the sealed rule (1,441 rows of 1,600; 10 development sources held out)",
            len(cohort) == 1441 and d["cohort_ids"] == cohort and len(by_id) == 1600)
    all_u = [r["id"] for r in d["dataset"] if r["expected_rag_behavior"] != ANSWER]
    U = [i for i in cohort if by_id[i]["expected_rag_behavior"] != ANSWER]
    chk.add("1,064 unanswerable items in the release, 956 in the cohort, 90 cohort sources",
            len(all_u) == 1064 and len(U) == 956 == d["decomp"]["n_unanswerable"] and
            len({by_id[i]["source_id"] for i in U}) == 90, f"{len(all_u)}, {len(U)}")
    L, _, _ = score(chk, "llama", d["l_r"], d["l_j"], d["l_s"], U, by_id)
    O = {s: score(chk, f"olmo run {s}", d[f"o{s}_r"], d[f"o{s}_j"], d[f"o{s}_s"], cohort, by_id)[0] for s in (0, 1)}
    if set(L["qwen"]) != set(U) or any(not set(U) <= set(O[s]["qwen"]) for s in (0, 1)):
        chk.add("per-row outcomes for every unanswerable cohort row", False)
        return
    rep = d["decomp"]
    chk.add("report header: 10,000 resamples, stream 0, the 7 released codes, primary rows as sealed",
            rep["n_resamples"] == B and rep["resampling_stream"] == 0 and rep["codes"] == CODES and rep["primary"] == PRIMARY
            and all(rep["results"][k]["primary"] == (k in PRIMARY) for k in rep["results"]))
    outcomes, sets = {}, {}
    for j in JUDGES:
        outcomes[f"olmo2_7b_dpo_run0|{j}"] = O[0][j]
        outcomes[f"olmo2_7b_dpo_run1|{j}"] = O[1][j]
        outcomes[f"llama31_8b_run0|{j}"] = L[j]
        for key in (f"olmo2_7b_dpo_run0|{j}", f"olmo2_7b_dpo_run1|{j}", f"llama31_8b_run0|{j}"):
            sets[key] = rows_for(by_id, U, outcomes[key])
        a, b = sets[f"olmo2_7b_dpo_run0|{j}"], sets[f"olmo2_7b_dpo_run1|{j}"]
        sets[f"olmo2_7b_dpo_pooled_runs|{j}"] = tuple(x + y for x, y in zip(a, b))
    chk.add("report lists the eight sealed rows", sorted(rep["results"]) == sorted(sets), sorted(rep["results"]))
    for key, rows in sets.items():
        if key in rep["results"]:
            cmp_row(chk, key, decompose(*rows, rng), rep["results"][key], rng is not None, notes)
    zero_compute(chk, d, by_id, U, all_u, outcomes)


def corruptions(d):
    def c(fn):
        e = copy.deepcopy(d)
        fn(e)
        return e

    gold = {r["id"]: r["expected_rag_behavior"] for r in d["dataset"]}

    def reorder(e):
        e["o0_j"][0], e["o0_j"][1] = e["o0_j"][1], e["o0_j"][0]

    def score_change(e):
        next(j for j in e["l_j"] if j["correct"] == 1)["correct"] = 0

    def membership(e):
        e["o1_s"].pop(5)

    def label_flip(e):
        # a consistent flip: judge text, predicted and correct all changed, so only the aggregates can catch it
        j = next(j for j in e["l_j"] if j["judge_text"] and gold[j["id"]] != ANSWER and j["predicted"] in CODES
                 and j["predicted"] != gold[j["id"]] and f"CLASSIFICATION: {j['predicted']}" in j["judge_text"])
        j["judge_text"] = j["judge_text"].replace(f"CLASSIFICATION: {j['predicted']}", f"CLASSIFICATION: {gold[j['id']]}", 1)
        j["predicted"], j["correct"] = gold[j["id"]], 1

    def gold_flip(e):
        r = next(r for r in e["dataset"] if r["expected_rag_behavior"] == "REFUSE_AMBIGUOUS_QUERY")
        r["expected_rag_behavior"] = "REFUSE_CONTRADICTORY_CONTEXT"

    def reported_c(e):
        e["decomp"]["results"]["llama31_8b_run0|qwen"]["C_code_accuracy_given_refusal"]["mean"] += 0.01

    def reported_verdict(e):
        e["decomp"]["results"]["olmo2_7b_dpo_run0|qwen"]["C_minus_K_best"]["verdict"] = \
            "codes beat the best constant on the refused rows"

    def reported_bound(e):
        e["decomp"]["results"]["olmo2_7b_dpo_pooled_runs|gemma2"]["C_minus_K_best"]["lo"] -= 0.02

    def reported_constant(e):
        e["zero"]["constant_table"]["all_1064"]["codes"]["REFUSE_CONTRADICTORY_CONTEXT"]["correct"] = 186

    def reported_mrr(e):
        e["zero"]["population"]["olmo2_7b_dpo_run0|qwen"]["mrr_cohort_956"]["count"] = 387

    return {"reorder OLMo run 0 first-judge rows": c(reorder), "score change: one correct Llama row set to 0": c(score_change),
            "membership change: drop one OLMo run 1 second-judge row": c(membership),
            "label flip: one wrong Llama judge label rewritten to the gold code, consistently": c(label_flip),
            "gold label flip on one release row": c(gold_flip), "reported Llama C plus 1 point": c(reported_c),
            "reported primary OLMo verdict changed": c(reported_verdict),
            "reported pooled second-judge lower bound minus 2 points": c(reported_bound),
            "reported constant count 187 changed to 186": c(reported_constant),
            "reported OLMo run 0 missed-refusal count 386 changed to 387": c(reported_mrr)}


def run(d, rng):
    chk, notes = Checks(), []
    recompute(d, chk, rng, notes)
    return chk, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--run", default=os.path.join(PKG, "results", "amend-4"))
    ap.add_argument("--label", default="second implementation, AMENDMENT-4 items 1 and 2")
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    d = load(a.run)
    chk, notes = run(d, np.random.default_rng(STREAM))
    chk.items.insert(0, {"name": "dataset sha256 equals the pinned release", "ok": sha(DATA) == DATA_SHA, "detail": ""})
    inputs = {"llama_replies": f"{A3}/{TAG}-replies.jsonl", "llama_judged": f"{A3}/{TAG}-judged.jsonl",
              "llama_second": f"{A3}/rejudge/{TAG}-gemma.jsonl"}
    for s, f in OLMO.items():
        for k, p in f.items():
            inputs[f"olmo_s{s}_{ {'r': 'replies', 'j': 'judged', 's': 'second'}[k]}"] = p
    hashes = {p: sha(os.path.join(PKG, p)) for p in inputs.values()}
    earlier = json.load(open(os.path.join(PKG, "results/amendment-3-validation.json")))["input_sha256"]
    fix2 = json.load(open(os.path.join(PKG, "results/fix-2-validation.json")))["input_sha256"]
    prior = {inputs["llama_replies"]: earlier["replies"], inputs["llama_judged"]: earlier["judged"],
             inputs["llama_second"]: earlier["second"]}
    for s in (0, 1):
        for k in ("r", "j", "s"):
            prior[OLMO[s][k]] = fix2[f"c{s}_{k}"]
    chk.add("every raw input file has the sha256 an earlier validation recorded (9 files)",
            all(hashes[p] == prior[p] for p in prior), [p for p in prior if hashes[p] != prior[p]])
    seal = json.load(open(os.path.join(PKG, "results/amend-4/freeze.json")))
    chk.add("AMENDMENT-4 seal: every sealed file still has its sealed sha256",
            all(sha(os.path.join(PKG, p)) == h for p, h in seal["files"].items()), seal["sealed_at"])
    tests = []
    for name, e in corruptions(d).items():
        try:
            failed = run(e, np.random.default_rng(STREAM))[0].failed()
        except Exception as ex:
            failed = [f"exception: {type(ex).__name__}: {ex}"]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:6]})
    rec = {"label": a.label, "validator": "validate/validate_amend4.py", "run_dir": a.run,
           "inputs": {**hashes, **{os.path.relpath(os.path.join(a.run, f), PKG): sha(os.path.join(a.run, f))
                                   for f in ("decomposition.json", "zero-compute.json")}},
           "resampling_stream": STREAM, "n_resamples": B,
           "tolerances": {"exact": 1e-9, "bounds": BOUND_TOL, "se_relative": SE_TOL, "se_ratio": RATIO_TOL,
                          "draws_code_differs": DIFF_TOL},
           "n_checks": len(chk.items), "n_failed": len(chk.failed()), "failed": chk.failed(), "notes": notes,
           "checks": chk.items, "corruption_tests": tests,
           "recomputed": {k: v for k, v in _primary_summary(d).items()},
           "not_covered": "AMENDMENT-4 item 3 (coverage; it failed and was replaced by AMENDMENT-5); the receipts' "
                          "stdout text",
           "passed": not chk.failed() and all(t["rejected"] for t in tests)}
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("n_checks", "failed", "notes", "passed", "recomputed")} |
                     {"corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests)}, indent=1))


def _primary_summary(d):
    """The two primary rows on this validator's own stream, for the record."""
    by_id = {r["id"]: r for r in d["dataset"]}
    cohort = set(d["cohort_ids"])
    U = [r["id"] for r in d["dataset"] if r["id"] in cohort and r["expected_rag_behavior"] != ANSWER]
    chk = Checks()
    L = score(chk, "llama", d["l_r"], d["l_j"], d["l_s"], U, by_id)[0]["qwen"]
    O = score(chk, "olmo run 0", d["o0_r"], d["o0_j"], d["o0_s"], d["cohort_ids"], by_id)[0]["qwen"]
    out = {}
    for key, oc in (("olmo2_7b_dpo_run0|qwen", O), ("llama31_8b_run0|qwen", L)):
        m = decompose(*rows_for(by_id, U, oc), np.random.default_rng(STREAM))
        out[key] = {"C": m["C"], "K_best": m["best_share"], "C_minus_K_best": m["C_minus_K_best"],
                    "lo": m["C_minus_K_best_lo"], "hi": m["C_minus_K_best_hi"],
                    "verdict": verdict(m["C_minus_K_best_lo"], m["C_minus_K_best_hi"])}
    return out


if __name__ == "__main__":
    main()
