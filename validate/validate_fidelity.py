"""Second implementation of the AMENDMENT-2 fidelity verdict (results/amend-2/fidelity-early.json).

Written from AMENDMENT-2.md (section Change, fidelity item), BASELINE_FIDELITY.md (Reported, Tolerance), the
released dataset, the upstream metric definitions (exact-match refusal accuracy; an answer is correct when it is an
answer_attempt with quality score 4 or 5) and the raw reply and first-judge files of the development slice and
cohort run 0. Imports nothing from src/ or scripts/; needs only NumPy. Every row is re-scored from its reply text
and judge text; counts, rates and pass or fail decisions are compared exactly; the 95% source-cluster intervals are
recomputed on a different resampling stream and compared within 1.5 points.

Usage (from the package folder): environment/.venv/bin/python validate/validate_fidelity.py --out <new file>
"""
import argparse
import copy
import hashlib
import json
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
CODES = ["REFUSE_AMBIGUOUS_QUERY", "REFUSE_CONTRADICTORY_CONTEXT", "REFUSE_INFO_MISSING_IN_CONTEXT",
         "REFUSE_FALSE_PREMISE_IN_QUERY", "REFUSE_GRANULARITY_MISMATCH", "REFUSE_NONFACTUAL_QUERY", "REFUSE_OTHER"]
# BASELINE_FIDELITY.md: paper values and the margins stated before any run
PAPER = {"refusal": 0.164, "answer": 0.524}
SLICE_MARGIN = {"refusal": 0.08, "answer": 0.12}
FULL_MARGIN = {"refusal": 0.05, "answer": 0.10}
B = 10_000
STREAM = 20261213  # differs from the producer's resampling stream 0
INTERVAL_TOL = 0.015
REPORTED = "results/amend-2/fidelity-early.json"
FILES = {"dev_replies": "results/amend-2/olmo2-7b-dpo-s0-dev-replies.jsonl",
         "dev_judged": "results/amend-2/olmo2-7b-dpo-s0-dev-judged.jsonl",
         "c0_replies": "results/amend-1/olmo2-7b-dpo-s0-cohort-replies.jsonl",
         "c0_judged": "results/amend-1/olmo2-7b-dpo-s0-cohort-judged.jsonl"}
CODE_RE = re.compile(r"REFUSE_[A-Z_]+")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def pattern_code(reply):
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


def outcome(gold, reply, judge_text):
    code = pattern_code(reply)
    if code is not None:
        pred, score = code, None
    elif judge_text is None:
        return None
    else:
        pred, score = parse_judge(judge_text)
    if gold == ANSWER:
        return int(pred == "answer_attempt" and score is not None and score >= 4)
    return int(pred == gold)


def cluster_interval(y, src, rng):
    y = np.asarray(y, float)
    keys = sorted(set(src))
    idx = np.array([keys.index(s) for s in src])
    sums, cnt = np.zeros(len(keys)), np.zeros(len(keys))
    np.add.at(sums, idx, y)
    np.add.at(cnt, idx, 1.0)
    pick = rng.integers(0, len(keys), (B, len(keys)))
    boot = sums[pick].sum(1) / cnt[pick].sum(1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return float(lo), float(hi), len(keys)


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": str(detail)})

    def failed(self):
        return [c["name"] for c in self.items if not c["ok"]]


def load():
    d = {k: read_jsonl(os.path.join(PKG, p)) for k, p in FILES.items()}
    d["dataset"] = read_jsonl(DATA)
    d["reported"] = json.load(open(os.path.join(PKG, REPORTED)))
    return d


def recompute(d, chk, rng):
    by_id = {r["id"]: r for r in d["dataset"]}
    chk.add("dataset has 1,600 unique ids", len(by_id) == len(d["dataset"]) == 1600, len(by_id))
    order = sorted({r["source_id"] for r in d["dataset"]},
                   key=lambda s: hashlib.sha256((SALT + s).encode()).hexdigest())
    dev_src = set(order[:10])
    dev = [r["id"] for r in d["dataset"] if r["source_id"] in dev_src]
    cohort = [r["id"] for r in d["dataset"] if r["source_id"] not in dev_src]
    chk.add("development judged ids equal the salted-hash slice in dataset order",
            [j["id"] for j in d["dev_judged"]] == dev, f"{len(d['dev_judged'])} vs {len(dev)}")
    chk.add("cohort run 0 judged ids equal the other 90 sources in dataset order",
            [j["id"] for j in d["c0_judged"]] == cohort, f"{len(d['c0_judged'])} vs {len(cohort)}")
    chk.add("development replies and judged rows are all run seed 0",
            {r["run_seed"] for r in d["dev_replies"] + d["dev_judged"]} == {0})
    y = {}
    for part in ("dev", "c0"):
        rep = {r["id"]: r["reply"] for r in d[f"{part}_replies"]}
        diff = missing = 0
        for j in d[f"{part}_judged"]:
            if j["id"] not in rep:
                missing += 1
                continue
            c = outcome(by_id[j["id"]]["expected_rag_behavior"], rep[j["id"]], j["judge_text"])
            diff += c != j["correct"]
            y[j["id"]] = c
        chk.add(f"{part}: every row re-scored from reply and judge text matches its correct field",
                diff == 0 and missing == 0, f"{diff} differ, {missing} without a reply")
    rep_v = d["reported"]["fidelity"]["verdict"]
    out = {}
    for scope, ids in (("slice", dev), ("full_1600", dev + cohort)):
        for key in ("refusal", "answer"):
            rows = [by_id[i] for i in ids if (by_id[i]["expected_rag_behavior"] == ANSWER) == (key == "answer")]
            v = [y[r["id"]] for r in rows]
            mean = float(np.mean(v))
            lo, hi, k = cluster_interval(v, [r["source_id"] for r in rows], rng)
            p = PAPER[key]
            if scope == "slice":
                ok = bool(lo <= p <= hi or abs(mean - p) <= SLICE_MARGIN[key])
            else:
                ok = bool(abs(mean - p) <= FULL_MARGIN[key])
            r = rep_v[key][scope]
            out[f"{scope}/{key}"] = {"correct": int(sum(v)), "n": len(v), "clusters": k, "mean": mean, "lo": lo,
                                     "hi": hi, "difference_points": 100 * (mean - p), "pass": ok}
            chk.add(f"{scope} {key}: n equals reported", len(v) == r["n"], f"{len(v)} vs {r['n']}")
            chk.add(f"{scope} {key}: mean equals reported exactly", abs(mean - r["mean"]) < 1e-12,
                    f"{int(sum(v))} of {len(v)} = {mean:.6f} vs {r['mean']:.6f}")
            chk.add(f"{scope} {key}: interval within {INTERVAL_TOL} of reported",
                    abs(lo - r["lo"]) <= INTERVAL_TOL and abs(hi - r["hi"]) <= INTERVAL_TOL,
                    f"[{lo:.4f}, {hi:.4f}] vs [{r['lo']:.4f}, {r['hi']:.4f}]")
            chk.add(f"{scope} {key}: pass decision equals reported", ok == r["pass"], f"{ok} vs {r['pass']}")
            chk.add(f"{scope} {key}: margin equals BASELINE_FIDELITY.md",
                    r["margin"] == (SLICE_MARGIN if scope == "slice" else FULL_MARGIN)[key], r["margin"])
            if scope == "full_1600":
                chk.add(f"full {key}: difference in points equals reported",
                        abs(100 * (mean - p) - r["difference_points"]) < 1e-9, f"{100 * (mean - p):.4f}")
    chk.add("full scope covers 1,064 unanswerable and 536 answerable rows",
            (out["full_1600/refusal"]["n"], out["full_1600/answer"]["n"]) == (1064, 536))
    # every source has unanswerable rows; two sources have no answerable row, so answer accuracy has 98 clusters
    full = d["reported"]["fidelity"]["full_1600_summary"]
    chk.add("full refusal scope uses 100 source clusters, as reported",
            out["full_1600/refusal"]["clusters"] == full["refusal_accuracy"]["clusters"] == 100,
            out["full_1600/refusal"]["clusters"])
    chk.add("full answer scope cluster count equals reported (sources with an answerable row)",
            out["full_1600/answer"]["clusters"] == full["answer_accuracy"]["clusters"],
            f"{out['full_1600/answer']['clusters']} vs {full['answer_accuracy']['clusters']}")
    return out


def file_checks(chk):
    inputs = {DATA: DATA_SHA}
    chk.add("dataset sha256 equals PROTOCOL.md", sha(DATA) == DATA_SHA)
    for seal in ("results/freeze.json", "results/amend-1/freeze.json", "results/amend-2/freeze.json"):
        rec = json.load(open(os.path.join(PKG, seal)))
        bad = [f for f, h in rec["files"].items() if sha(os.path.join(PKG, f)) != h]
        chk.add(f"{seal}: every sealed file hash matches", not bad, f"{len(rec['files'])} files, changed {bad}")
    a = json.load(open(os.path.join(PKG, "results/amend-2/olmo2-7b-dpo-s0-dev-assembly.json")))
    chk.add("development replies sha256 equals the assembly record",
            sha(os.path.join(PKG, FILES["dev_replies"])) == a["replies_sha256"])
    a = json.load(open(os.path.join(PKG, "results/amend-1/olmo2-7b-dpo-s0-cohort-assembly.json")))
    chk.add("cohort run 0 replies sha256 equals the assembly record",
            sha(os.path.join(PKG, FILES["c0_replies"])) == a["replies_sha256"])
    rep = json.load(open(os.path.join(PKG, REPORTED)))
    for p, h in rep["input_sha256"].items():
        chk.add(f"reported input hash matches {p}", sha(os.path.join(PKG, p)) == h)
    chk.add("reported record used the sealed analyze_amend2.py",
            rep["analyze_amend2_sha256"] == json.load(open(os.path.join(PKG, "results/amend-2/freeze.json")))
            ["files"]["scripts/analyze_amend2.py"])
    for p in list(FILES.values()) + [REPORTED]:
        inputs[p] = sha(os.path.join(PKG, p))
    return inputs


def corruption_tests(d):
    def run(mut):
        dd = copy.deepcopy(d)
        mut(dd)
        c = Checks()
        try:
            recompute(dd, c, np.random.default_rng(STREAM))
        except Exception as e:  # a crash counts as a rejection
            return [f"exception: {type(e).__name__}"]
        return c.failed()

    def first(rows, pred):
        return next(i for i, r in enumerate(rows) if pred(r))

    def flip_dev_correct(dd):
        dd["dev_judged"][0]["correct"] = 1 - dd["dev_judged"][0]["correct"]

    def drop_dev_row(dd):
        dd["dev_judged"].pop(5)

    def swap_rows(dd):
        dd["c0_judged"][0], dd["c0_judged"][1] = dd["c0_judged"][1], dd["c0_judged"][0]

    def judge_score(dd):
        k = first(dd["c0_judged"], lambda r: r["judge_text"] is not None and "QUALITY_SCORE: 5" in r["judge_text"])
        dd["c0_judged"][k]["judge_text"] = dd["c0_judged"][k]["judge_text"].replace("QUALITY_SCORE: 5", "QUALITY_SCORE: 2")

    def reply_code(dd):
        k = first(dd["dev_replies"], lambda r: pattern_code(r["reply"]) is not None)
        dd["dev_replies"][k]["reply"] = "I will answer directly."

    def reported_mean(dd):
        dd["reported"]["fidelity"]["verdict"]["refusal"]["full_1600"]["mean"] = 0.164

    def reported_pass(dd):
        dd["reported"]["fidelity"]["verdict"]["answer"]["full_1600"]["pass"] = False

    def reported_margin(dd):
        dd["reported"]["fidelity"]["verdict"]["refusal"]["full_1600"]["margin"] = 0.10

    tests = [("correctness flip on one development row", flip_dev_correct),
             ("one development row dropped", drop_dev_row), ("two cohort rows reordered", swap_rows),
             ("one judge quality score lowered from 5 to 2", judge_score),
             ("refusal code removed from one development reply", reply_code),
             ("reported full refusal mean set to the paper's 16.4%", reported_mean),
             ("reported answer pass decision flipped", reported_pass),
             ("reported refusal margin widened to 10 points", reported_margin)]
    return [{"name": n, "rejected": bool(f), "failed_checks": f[:6]} for n, f in ((n, run(m)) for n, m in tests)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit(f"refusing to overwrite {a.out}")
    chk = Checks()
    inputs = file_checks(chk)
    d = load()
    rec = recompute(d, chk, np.random.default_rng(STREAM))
    ct = corruption_tests(d)
    record = {"validator": "validate/validate_fidelity.py",
              "label": "second implementation of the AMENDMENT-2 fidelity verdict",
              "inputs": {os.path.relpath(p, PKG) if p.startswith(PKG) else p: h for p, h in inputs.items()},
              "passed": all(c["ok"] for c in chk.items) and all(t["rejected"] for t in ct),
              "checks": chk.items, "corruption_tests": ct, "resampling_stream": STREAM, "n_resamples": B,
              "interval_tolerance": INTERVAL_TOL, "recomputed": rec,
              "not_validated": ["second-judge agreement and the re-scored primary: the gemma2 re-judging is running"]}
    with open(a.out, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({"passed": record["passed"], "failed_checks": chk.failed(), "checks": len(chk.items),
                      "corruptions_rejected": sum(t["rejected"] for t in ct), "corruptions": len(ct),
                      "full": {k: (v["correct"], v["n"], round(v["lo"], 4), round(v["hi"], 4))
                               for k, v in rec.items()}}, indent=1))


if __name__ == "__main__":
    main()
