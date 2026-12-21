"""Check one case exported by the site's "Download this case" button.

Usage, from the package folder: python3 website/tools/check_export.py <exported.json>
Exit 0 when the export matches the data file it names, the claims it cites and the judged result files; 1 otherwise.
"""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = [os.path.join(PKG, "website", d, "data.json") for d in ("dist", "public")]
JUDGED = {"0": "results/amend-1/olmo2-7b-dpo-s0-cohort-judged.jsonl", "1": "results/amend-1/olmo2-7b-dpo-s1-cohort-judged.jsonl"}
# AMENDMENT-3: Llama-3.1-8B-Instruct run 0, first-judge labels
LLAMA = "results/amend-3/llama31-8b-s0-cohortU-judged.jsonl"


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main(path):
    exp = json.load(open(path))
    data_path = next((p for p in DATA if os.path.exists(p)), None)
    if not data_path:
        fail("no website data.json to check against")
    data = json.load(open(data_path))
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        fail("data.json does not match its own data_sha256")
    for key in ("schema", "package_version", "data_sha256"):
        if exp.get(key) != data.get(key):
            fail(f"{key} in the export ({exp.get(key)}) differs from data.json ({data.get(key)})")
    claims = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    if not exp.get("claim_ids") or not set(exp["claim_ids"]) <= claims:
        fail(f"claim ids {exp.get('claim_ids')} are not all in claims.json")
    cell = next((c for c in data["cells"] if c["key"] == exp.get("case_key")), None)
    if cell is None:
        fail(f"case {exp.get('case_key')} is not in data.json")
    if (exp.get("class"), exp.get("intensity")) != (cell["class"], cell["intensity"]):
        fail("class or intensity differs from the case")
    want = [{"id": i["id"], "generator": i["generator"], "expected": i["expected"],
             "runs": {s: {"predicted": i["runs"][s]["predicted"], "correct": i["runs"][s]["correct"]} for s in ("0", "1")},
             "llama_run0": {"predicted": i["llama"]["predicted"], "correct": i["llama"]["correct"]}}
            for i in cell["items"]]
    if exp.get("items") != want:
        fail("items differ from the case in data.json")
    counts = {s: sum(i["runs"][s]["correct"] for i in want) for s in ("0", "1")}
    if exp.get("right_counts") != counts:
        fail(f"right_counts {exp.get('right_counts')} differ from the recount {counts}")
    llama_right = sum(i["llama_run0"]["correct"] for i in want)
    if exp.get("llama_right_count") != llama_right:
        fail(f"llama_right_count {exp.get('llama_right_count')} differs from the recount {llama_right}")
    ids = {i["id"] for i in want}
    for s, rel in JUDGED.items():
        rows = {r["id"]: r for r in map(json.loads, open(os.path.join(PKG, rel))) if r["id"] in ids}
        for i in want:
            r = rows.get(i["id"])
            if r is None or r["predicted"] != i["runs"][s]["predicted"] or r["correct"] != i["runs"][s]["correct"]:
                fail(f"{i['id']} run {s} differs from {rel}")
    rows = {r["id"]: r for r in map(json.loads, open(os.path.join(PKG, LLAMA))) if r["id"] in ids}
    for i in want:
        r = rows.get(i["id"])
        if r is None or r["predicted"] != i["llama_run0"]["predicted"] or r["correct"] != i["llama_run0"]["correct"]:
            fail(f"{i['id']} Llama run 0 differs from {LLAMA}")
    print(f"PASS export: case {cell['class']} {cell['intensity']}, {len(want)} writers, OLMo right in run 0 {counts['0']}, run 1 {counts['1']}, "
          f"Llama right in run 0 {llama_right}; matches data.json and all three judged files")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        fail("usage: check_export.py <exported.json>")
    main(sys.argv[1])
