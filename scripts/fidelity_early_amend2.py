"""Early read of the AMENDMENT-2 fidelity verdict with the sealed code, before the second judge ends.

Usage: fidelity_early_amend2.py [out.json]   (default results/amend-2/fidelity-early.json)

The sealed scripts/analyze_amend2.py after() computes the fidelity block from two first-judge files only: the
development slice (results/amend-2/olmo2-7b-dpo-s0-dev-judged.jsonl, complete since 09:39 on 12 Dec) and cohort
run 0. Its second-judge blocks wait for the gemma2 re-judging of about 2,100 replies. This wrapper imports the
sealed module unchanged, runs after(), and keeps only the fidelity block, in a new file. It never writes
results/amend-2/analysis-after.json, which the driver writes when it ends; that file's fidelity block must equal
this one (same code, same inputs, resampling stream 0).
"""
import hashlib
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, "../../toolkit")
import analyze_amend2 as A  # noqa: E402
from prt.integrity import check_seal, open_new  # noqa: E402


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(A.RUN, "fidelity-early.json")
    changed = (check_seal(PKG) + check_seal(PKG, "results/amend-1/freeze.json")
               + check_seal(PKG, "results/amend-2/freeze.json"))
    if changed:
        sys.exit(f"seal check failed: {changed}")
    res, _ = A.after()
    if not isinstance(res["fidelity"], dict):
        sys.exit(f"fidelity not computable: {res['fidelity']}")
    rec = {"source": "scripts/analyze_amend2.py after(), fidelity block only",
           "analyze_amend2_sha256": sha(os.path.join(PKG, "scripts", "analyze_amend2.py")),
           "input_sha256": {p: sha(os.path.join(PKG, p)) for p in res["fidelity"]["inputs"]},
           "n_resamples": res["n_resamples"], "resampling_stream": res["resampling_stream"],
           "fidelity": res["fidelity"]}
    with open_new(out_path) as f:
        json.dump(rec, f, indent=1)
    v = res["fidelity"]["verdict"]
    print(json.dumps({k: v[k] for k in ("refusal", "answer")}, indent=1))


if __name__ == "__main__":
    main()
