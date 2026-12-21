"""Fix round 3: derived numbers for the fidelity-tolerance claim and the paper quotes behind C62, from stored files only.

Writes results/findings/fix3-derived.json. Run: python3 findings/derive_fix3.py
"""
import hashlib
import json
import os
import re

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(rel):
    with open(os.path.join(PKG, rel), encoding="utf-8") as f:
        return json.load(f)


def main():
    paper = load("results/amend-2/fidelity-early.json")["fidelity"]["verdict"]["refusal"]["paper"]
    z2 = load("results/fix-2/zero-compute.json")["second_judge_answer_accuracy"]
    qwen = z2["qwen|full_1600_run0"]["mean"]
    gemma = z2["gemma2|full_1600_run0"]["mean"]
    uniform = load("results/amend-4/zero-compute.json")["uniform_code"]
    const = load("results/amend-4/zero-compute.json")["constant_table"]["cohort_956"]["best_rate"]
    llama = load("results/amend-3/analysis-primary.json")["qwen"]["a_floor_check"]["refusal_accuracy"]["mean"]
    lo, hi = paper - 0.05, paper + 0.05
    out = {
        "source": "results/amend-2/fidelity-early.json, results/fix-2/zero-compute.json, results/amend-4/zero-compute.json, "
                  "results/amend-3/analysis-primary.json",
        "refusal_window": {"paper": paper, "lo": lo, "hi": hi,
                           "uniform_code_inside": lo <= uniform <= hi,
                           "best_constant_inside": lo <= const <= hi,
                           "llama_run0_inside": lo <= llama <= hi},
        "answer_judge_gap_points": (qwen - gemma) * 100,
    }
    paper = os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache/papers/arxiv-2510.10390/eacl.txt")
    raw = open(paper, encoding="utf-8").read()
    flat = re.sub(r"\s+", " ", raw)
    want = ["sub-skills: detection (knowing when to refuse) and",
            "Category Accuracy: Given correct refusal deci-",
            "Correct Refusal Rate: The percentage of unan-",
            "Figure 6: RefusalBench-NQ: Refusal detection F1 vs. cate-"]
    out["paper_quotes"] = {"file": "cache/papers/arxiv-2510.10390/eacl.txt (EACL 2026 version, shared cache)",
                           "sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
                           "found": {q: (q in flat) for q in want}}
    assert all(out["paper_quotes"]["found"].values()), out["paper_quotes"]
    path = os.path.join(PKG, "results/findings/fix3-derived.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
