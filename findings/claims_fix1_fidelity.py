"""Fix round 1, fidelity: reword C2 and add C25 and C26 from the AMENDMENT-2 fidelity verdict, then rewrite CLAIMS.md.

The verdict comes from results/amend-2/fidelity-early.json (the sealed analyze_amend2.py after() fidelity block,
run by scripts/fidelity_early_amend2.py), its second implementation results/amend-2/fidelity-validation.json and
its clean rerun results/fidelity-rerun.json. Run once: python3 findings/claims_fix1_fidelity.py, then
python3 findings/check_claims.py.
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = "results/extension/analysis.json"
F = "results/amend-2/fidelity-early.json"
FV = "results/amend-2/fidelity-validation.json"
FR = "results/fidelity-rerun.json"
R, A = f"{F}#/fidelity/verdict/refusal", f"{F}#/fidelity/verdict/answer"
S = f"{F}#/fidelity/slice_summary"


def v(value, src, scale=100, digits=1):
    return {"value": value, "from": src, "scale": scale, "digits": digits}


def has(value, src, text):
    return {"value": value, "from": src, "contains": text}


C2 = ("The paper's refusal accuracy for this checkpoint, about 16.4% read off its Figure 10, is over the 1,064 unanswerable "
      "items of all 1,600 with a Claude-4-Sonnet judge; our two-run cohort numbers cover 956 of those items with a local "
      "judge, and C25 compares all 1,600 items in one run.",
      [has("16.4", "BASELINE_FIDELITY.md", "16.4%"), v("1,064", "results/findings/dataset-counts.json#/unanswerable", 1, 0),
       v("1,600", "results/findings/dataset-counts.json#/n_rows", 1, 0), v("956", f"{EXT}#/primary/n_rows", 1, 0)])

NEW = [
    ("C25", "actual local execution",
     "On all 1,600 RefusalBench-NQ items in one sampling run (development slice plus cohort run 0, 4-bit weights, a local "
     "judge), OLMo-2-1124-7B-DPO's refusal accuracy was 15.4% (164 of 1,064; 95% interval over 100 source clusters 13.0 "
     "to 18.0), 1.0 point below the paper's Figure 10 reading of about 16.4% and inside the 5 point tolerance locked "
     "before the seal; answer accuracy was 57.5% (308 of 536; 51.0 to 63.8), 5.1 points above the printed 52.4% and "
     "inside the 10 point tolerance.",
     [v("1,600", f"{F}#/fidelity/full_1600_summary/n_rows", 1, 0), v("15.4", f"{R}/full_1600/mean"),
      has("164", FV, "164 of 1064"), v("1,064", f"{R}/full_1600/n", 1, 0), has("95", "PROTOCOL.md", "95%"),
      v("100", f"{F}#/fidelity/full_1600_summary/refusal_accuracy/clusters", 1, 0),
      v("13.0", f"{R}/full_1600/lo"), v("18.0", f"{R}/full_1600/hi"),
      v("1.0", f"{R}/full_1600/difference_points", -1, 1), v("16.4", f"{R}/paper"),
      v("5", f"{R}/full_1600/margin", 100, 0), v("57.5", f"{A}/full_1600/mean"), has("308", FV, "308 of 536"),
      v("536", f"{A}/full_1600/n", 1, 0), v("51.0", f"{A}/full_1600/lo"), v("63.8", f"{A}/full_1600/hi"),
      v("5.1", f"{A}/full_1600/difference_points", 1, 1), v("52.4", f"{A}/paper"),
      v("10", f"{A}/full_1600/margin", 100, 0)]),
    ("C26", "separately implemented local validation",
     "On the 159-row development slice alone (10 sources), refusal accuracy was 15.7% (17 of 108; 9.0 to 22.6) and answer "
     "accuracy 51.0% (26 of 51; 29.6 to 68.3); both intervals contain the paper's values, so the slice passes its 8 and "
     "12 point tolerances. A second implementation matched every count and decision (40 of 40 checks, 8 of 8 planted "
     "corruptions rejected), and a clean rerun in a fresh tree reproduced all 83 fidelity fields exactly.",
     [v("159", f"{S}/n_rows", 1, 0), v("10", f"{S}/refusal_accuracy/clusters", 1, 0),
      v("15.7", f"{R}/slice/mean"), has("17", FV, "17 of 108"), v("108", f"{R}/slice/n", 1, 0),
      v("9.0", f"{R}/slice/lo"), v("22.6", f"{R}/slice/hi"), v("51.0", f"{A}/slice/mean"), has("26", FV, "26 of 51"),
      v("51", f"{A}/slice/n", 1, 0), v("29.6", f"{A}/slice/lo"), v("68.3", f"{A}/slice/hi"),
      v("8", f"{R}/slice/margin", 100, 0), v("12", f"{A}/slice/margin", 100, 0),
      {"value": "40", "from": f"{FV}#/checks", "rule": "count_ok"},
      {"value": "8", "from": f"{FV}#/corruption_tests", "rule": "count_rejected"},
      v("83", f"{FR}#/compared_fields", 1, 0)]),
]


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    by_id = {c["id"]: c for c in doc["claims"]}
    c = by_id["C2"]
    c["text"], c["checks"] = C2
    c["display_values"] = [k["value"] for k in c["checks"]]
    c["evidence"] = sorted({k["from"] for k in c["checks"]})
    for cid, label, text, checks in NEW:
        if cid in by_id:
            continue
        doc["claims"].append({"id": cid, "text": text, "label": label, "evidence": sorted({k["from"] for k in checks}),
                              "display_values": [k["value"] for k in checks], "checks": checks})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    md = open(os.path.join(PKG, "CLAIMS.md"), encoding="utf-8").read()
    head = md.split("\n## C1 ")[0].rstrip() + "\n"
    parts = [head]
    for c in doc["claims"]:
        ev = ", ".join(f"`{e}`" for e in c["evidence"])
        parts.append(f"\n## {c['id']} ({c['label']})\n\n{c['text']}\n\nEvidence: {ev}\n")
    open(os.path.join(PKG, "CLAIMS.md"), "w", encoding="utf-8").write("".join(parts))


if __name__ == "__main__":
    main()
