"""Data note for fix round 2: rows of the released file that share an identical (perturbed_query, perturbed_context).

Counts only, from the dataset; no model reply is read. Writes results/fix-2/data-notes.json.
Run: python3 findings/data_notes_fix2.py
"""
import collections
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
from rb.data import load_rows, split  # noqa: E402


def groups(rows):
    by_input = collections.defaultdict(list)
    for r in rows:
        by_input[(r["perturbed_query"], r["perturbed_context"])].append(r)
    return [g for g in by_input.values() if len(g) > 1]


def summary(rows):
    gs = groups(rows)
    conflicting = [g for g in gs if len({r["expected_rag_behavior"] for r in g}) > 1]
    return {
        "rows": len(rows),
        "groups_with_identical_input": len(gs),
        "rows_in_those_groups": sum(len(g) for g in gs),
        "groups_with_two_or_more_gold_labels": len(conflicting),
        "conflicting_groups": [
            [{"id": r["id"], "gold": r["expected_rag_behavior"], "class": r["perturbation_class"],
              "intensity": r["intensity"], "generator": r["generator_model"]} for r in g]
            for g in conflicting
        ],
    }


def main():
    rows = load_rows()
    _, cohort = split(rows)
    out = {"full_release": summary(rows), "cohort": summary(cohort)}
    path = os.path.join(PKG, "results", "fix-2", "data-notes.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps({k: {x: v[x] for x in v if x != "conflicting_groups"} for k, v in out.items()}, indent=1))
    print(json.dumps(out["full_release"]["conflicting_groups"], indent=1))


if __name__ == "__main__":
    main()
