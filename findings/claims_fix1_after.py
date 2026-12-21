"""Fix round 1 resume: add C27 to C30 from the AMENDMENT-2 after analysis (second judge) and reword C1.

Sources: results/amend-2/analysis-after.json (the sealed analyze_amend2.py after, run by the driver), its second
implementation results/amendment-2-after-validation.json and its clean rerun results/amendment-2-after-rerun.json.
Run once: python3 findings/claims_fix1_after.py, then python3 findings/check_claims.py.
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AA = "results/amend-2/analysis-after.json"
AV = "results/amendment-2-after-validation.json"
AR = "results/amendment-2-after-rerun.json"
JA = f"{AA}#/judge_agreement"
SP = f"{AA}#/second_judge_primary"
KP = f"{AV}#/recomputed/agreement"


def v(value, src, scale=100, digits=1):
    return {"value": value, "from": src, "scale": scale, "digits": digits}


def has(value, src, text):
    return {"value": value, "from": src, "contains": text}


GEN = [("claude", "Claude-4-Sonnet"), ("deepseek", "DeepSeek-R1"), ("gpt", "GPT-4o"), ("nova", "Nova-Pro")]

C1_TEXT = ("On 956 unanswerable items from 90 cohort source questions, OLMo-2-7B-DPO named the exact refusal code on "
           "15.4% (95% source-cluster interval 12.7 to 18.1) in sampling run 0 and 15.9% (13.4 to 18.5) in sampling run 1.")

c27_text = ("A second judge from another model family (gemma2:9b-instruct, blind to the item writer) re-labelled the 2,121 "
            "replies the first judge had decided: the two judges gave the same label on 88.4% (1,875 of 2,121; 95% "
            "source-cluster interval 86.2 to 90.2) and the same correctness on 90.8% (89.1 to 92.4), Cohen's kappa 0.78. "
            "Label agreement by item writer: ")
c27_checks = [v("2,121", f"{JA}/all/units", 1, 0), v("88.4", f"{JA}/all/label_agreement/mean"),
              v("1,875", f"{KP}/label_agree", 1, 0), has("95", "PROTOCOL.md", "95%"),
              v("86.2", f"{JA}/all/label_agreement/lo"), v("90.2", f"{JA}/all/label_agreement/hi"),
              v("90.8", f"{JA}/all/correctness_agreement/mean"), v("89.1", f"{JA}/all/correctness_agreement/lo"),
              v("92.4", f"{JA}/all/correctness_agreement/hi"), v("0.78", f"{JA}/all/correctness_kappa", 1, 2)]
parts = []
for key, name in GEN:
    la = json.load(open(os.path.join(PKG, AA)))["judge_agreement"]["per_generator"][key]["label_agreement"]
    m, lo, hi = (f"{la[k] * 100:.1f}" for k in ("mean", "lo", "hi"))
    parts.append(f"{name} {m}% ({lo} to {hi})")
    base = f"{JA}/per_generator/{key}/label_agreement"
    c27_checks += [v(m, f"{base}/mean"), v(lo, f"{base}/lo"), v(hi, f"{base}/hi")]
c27_text += ", ".join(parts) + "."

NEW = [
    ("C27", "actual local execution", c27_text, c27_checks),
    ("C28", "actual local execution",
     "With the second judge's labels on those replies, refusal accuracy on the 956 cohort unanswerable items was 15.0% "
     "(143 of 956; 12.3 to 17.6) in run 0 and 16.1% (154 of 956; 13.4 to 18.9) in run 1, and the pooled generator "
     "contrast kept its sealed decision, no dependence beyond margin: the largest gap was 3.0 points (Claude-4-Sonnet "
     "minus GPT-4o, simultaneous 95% interval -3.3 to 9.2), and every simultaneous bound lay between -7.8 and 9.2.",
     [v("956", f"{SP}/pooled_contrast/n_rows", 1, 0), v("15.0", f"{SP}/refusal_accuracy/run0/mean"),
      v("143", f"{AV}#/recomputed/second_judge_primary/correct/0", 1, 0),
      v("12.3", f"{SP}/refusal_accuracy/run0/lo"), v("17.6", f"{SP}/refusal_accuracy/run0/hi"),
      v("16.1", f"{SP}/refusal_accuracy/run1/mean"),
      v("154", f"{AV}#/recomputed/second_judge_primary/correct/1", 1, 0),
      v("13.4", f"{SP}/refusal_accuracy/run1/lo"), v("18.9", f"{SP}/refusal_accuracy/run1/hi"),
      has("no dependence beyond margin", f"{SP}/pooled_contrast/decision", "no dependence beyond margin"),
      v("3.0", f"{SP}/pooled_contrast/largest_abs_gap"), has("95", "PROTOCOL.md", "95%"),
      v("-3.3", f"{SP}/pooled_contrast/pairs/claude-gpt/sim_lo"),
      v("9.2", f"{SP}/pooled_contrast/pairs/claude-gpt/sim_hi"),
      v("-7.8", f"{SP}/pooled_contrast/pairs/gpt-nova/sim_lo")]),
    ("C29", "actual local execution",
     "Under the second judge each sampling run alone stayed inconclusive: run 0's largest gap was 2.3 points (GPT-4o "
     "minus Nova-Pro, simultaneous -5.7 to 10.4) and run 1's was 7.7 points (Claude-4-Sonnet minus GPT-4o, simultaneous "
     "-0.5 to 15.9). The second judge counted 604 of the 2,121 re-judged replies correct against the first judge's 683, "
     "and changed the outcome of 24 of 956 unanswerable rows in each run.",
     [has("inconclusive", f"{SP}/per_run_contrast/run0/decision", "inconclusive"),
      v("2.3", f"{SP}/per_run_contrast/run0/largest_abs_gap"),
      v("-5.7", f"{SP}/per_run_contrast/run0/pairs/gpt-nova/sim_lo"),
      v("10.4", f"{SP}/per_run_contrast/run0/pairs/gpt-nova/sim_hi"),
      v("7.7", f"{SP}/per_run_contrast/run1/largest_abs_gap"),
      v("-0.5", f"{SP}/per_run_contrast/run1/pairs/claude-gpt/sim_lo"),
      v("15.9", f"{SP}/per_run_contrast/run1/pairs/claude-gpt/sim_hi"),
      v("604", f"{JA}/all/second_judge_correct", 1, 0), v("2,121", f"{JA}/all/units", 1, 0),
      v("683", f"{JA}/all/first_judge_correct", 1, 0),
      v("24", f"{AV}#/recomputed/second_judge_primary/rows_whose_outcome_changed/0", 1, 0),
      v("956", f"{SP}/per_run_contrast/run0/n_rows", 1, 0)]),
]

kap_text = ("A second implementation recomputed the after analysis from the judged files (97 of 97 checks, 9 of 9 planted "
            "corruptions rejected) and added the kappa intervals the sealed analysis left out: overall 0.78 (0.74 to "
            "0.82); ")
kap_checks = [{"value": "97", "from": f"{AV}#/checks", "rule": "count_ok"},
              {"value": "9", "from": f"{AV}#/corruption_tests", "rule": "count_rejected"},
              v("0.78", f"{KP}/all/kappa/kappa", 1, 2), v("0.74", f"{KP}/all/kappa/lo", 1, 2),
              v("0.82", f"{KP}/all/kappa/hi", 1, 2)]
kp = json.load(open(os.path.join(PKG, AV)))["recomputed"]["agreement"]["per_generator"]
kparts = []
for key, name in GEN:
    k = kp[key]["kappa"]
    m, lo, hi = (f"{k[x]:.2f}" for x in ("kappa", "lo", "hi"))
    kparts.append(f"{name} {m} ({lo} to {hi})")
    kap_checks += [v(m, f"{KP}/per_generator/{key}/kappa/kappa", 1, 2), v(lo, f"{KP}/per_generator/{key}/kappa/lo", 1, 2),
                   v(hi, f"{KP}/per_generator/{key}/kappa/hi", 1, 2)]
kap_text += ", ".join(kparts) + (". A clean rerun in a fresh environment reproduced all 299 fields of the after analysis "
                                 "exactly.")
kap_checks.append(v("299", f"{AR}#/observed/leaf_fields_compared", 1, 0))
NEW.append(("C30", "separately implemented local validation", kap_text, kap_checks))


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    by_id = {c["id"]: c for c in doc["claims"]}
    by_id["C1"]["text"] = C1_TEXT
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
    out = [head]
    for c in doc["claims"]:
        ev = ", ".join(f"`{e}`" for e in c["evidence"])
        out.append(f"\n## {c['id']} ({c['label']})\n\n{c['text']}\n\nEvidence: {ev}\n")
    open(os.path.join(PKG, "CLAIMS.md"), "w", encoding="utf-8").write("".join(out))


if __name__ == "__main__":
    main()
