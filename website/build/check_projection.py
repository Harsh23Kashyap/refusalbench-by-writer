"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference.

The figures and cells are rebuilt from the sources with the same functions that wrote them, then compared field by
field; each figure value is also read back from its claim by id and index.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import project_data  # noqa: E402

PKG = project_data.PKG
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def walk(node, out):
    if isinstance(node, dict):
        if {"claim", "i", "value"} <= set(node):
            out.append(node)
        for v in node.values():
            walk(v, out)
    elif isinstance(node, list):
        for v in node:
            walk(v, out)


def main():
    data = json.load(open(DIST))
    source = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    claims = {c["id"]: c for c in source}
    problems = []
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    refs = []
    walk(data["figures"], refs)
    for r in refs:
        if claims[r["claim"]]["display_values"][r["i"]] != r["value"]:
            problems.append(f"figure value {r['value']} is not {r['claim']}[{r['i']}]")
    if data["figures"] != project_data.figures(source):
        problems.append("figures differ from a rebuild")
    cells, totals = project_data.cells()
    if data["cells"] != cells:
        problems.append("cells differ from a rebuild from the dataset and judged files")
    if data["redaction"] != totals:
        problems.append("redaction counts differ from a rebuild")
    if data.get("duplicate") != project_data.duplicate():
        problems.append("duplicate-input pair differs from a rebuild from the released file")
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the file")
    for p in problems:
        print("FAIL", p)
    print(f"projection check {'FAIL' if problems else 'PASS'}: {len(data['claims'])} claims, {len(refs)} figure values, "
          f"{len(cells)} cases, {sum(len(c['items']) for c in cells)} items")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
