"""Fix round 2 resume: replace the unrun C40 with the AMENDMENT-3 results and add C41 to C49.

Sources: results/amend-3/analysis-primary.json and analysis-after.json (driver rc 0, 13 Dec 10:55), the second
implementations results/amendment-3-validation.json and results/amendment-3-after-validation.json, and the clean
rerun results/amendment-3-rerun.json. Run once: python3 findings/claims_amend3.py, then python3 findings/check_claims.py.
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = "results/amend-3/analysis-primary.json"
A = "results/amend-3/analysis-after.json"
V = "results/amendment-3-validation.json"
VA = "results/amendment-3-after-validation.json"
R = "results/amendment-3-rerun.json"
AB = "results/amend-2/analysis-base.json"
CM = f"{P}#/confusion_matrix_qwen"
OCM = f"{AB}#/confusion_matrix/rows_gold_cols_predicted/run0"
FP, GR, MI = "REFUSE_FALSE_PREMISE_IN_QUERY", "REFUSE_GRANULARITY_MISMATCH", "REFUSE_INFO_MISSING_IN_CONTEXT"


def v(value, src, scale=100, digits=1):
    return {"value": value, "from": src, "scale": scale, "digits": digits}


def n(value, src):
    return v(value, src, 1, 0)


def has(value, src, text):
    return {"value": value, "from": src, "contains": text}


def rule(value, src, name):
    return {"value": value, "from": src, "rule": name}


SCOPE = ("AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally "
         "hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.")

NEW = [
    ("C40", "actual local execution", SCOPE,
     "On the 956 unanswerable cohort items, Llama-3.1-8B-Instruct (4-bit, sampling run 0) named the exact refusal code "
     "on 17.2% (95% source-cluster interval 14.6 to 19.8) under the first judge, against 17.8% for always naming the "
     "missing-information code: a difference of -0.6 points (-3.3 to 2.1), not separable from that floor. Under the "
     "second judge it was 16.3% (14.0 to 18.7).",
     [n("956", f"{P}#/qwen/a_floor_check/refusal_accuracy/n"),
      v("17.2", f"{P}#/qwen/a_floor_check/refusal_accuracy/mean"),
      v("14.6", f"{P}#/qwen/a_floor_check/refusal_accuracy/lo"),
      v("19.8", f"{P}#/qwen/a_floor_check/refusal_accuracy/hi"),
      v("17.8", f"{P}#/qwen/a_floor_check/always_info_missing"),
      v("-0.6", f"{P}#/qwen/a_floor_check/minus_always_info_missing/mean"),
      v("-3.3", f"{P}#/qwen/a_floor_check/minus_always_info_missing/lo"),
      v("2.1", f"{P}#/qwen/a_floor_check/minus_always_info_missing/hi"),
      has("not separable", f"{P}#/qwen/a_floor_check/verdict", "not separable from the floor"),
      v("16.3", f"{P}#/gemma2/a_floor_check/refusal_accuracy/mean"),
      v("14.0", f"{P}#/gemma2/a_floor_check/refusal_accuracy/lo"),
      v("18.7", f"{P}#/gemma2/a_floor_check/refusal_accuracy/hi")]),
    ("C41", "actual local execution", SCOPE,
     "Neither checkpoint clears the constant code under either judge: OLMo-2-7B-DPO run 0 is 2.4 points below it "
     "(-5.2 to 0.4) under the first judge and 2.8 points below it (-5.6 to -0.1) under the second, and Llama-3.1-8B-"
     "Instruct is 1.5 points below it (-4.1 to 1.2) under the second judge. Two model families and two judges sit at "
     "the 17.8% floor, so the generator question stays open for models above it.",
     [v("-2.4", f"{P}#/qwen/olmo_run0_floor_check/minus_always_info_missing/mean"),
      v("-5.2", f"{P}#/qwen/olmo_run0_floor_check/minus_always_info_missing/lo"),
      v("0.4", f"{P}#/qwen/olmo_run0_floor_check/minus_always_info_missing/hi"),
      v("-2.8", f"{P}#/gemma2/olmo_run0_floor_check/minus_always_info_missing/mean"),
      v("-5.6", f"{P}#/gemma2/olmo_run0_floor_check/minus_always_info_missing/lo"),
      v("-0.1", f"{P}#/gemma2/olmo_run0_floor_check/minus_always_info_missing/hi"),
      v("-1.5", f"{P}#/gemma2/a_floor_check/minus_always_info_missing/mean"),
      v("-4.1", f"{P}#/gemma2/a_floor_check/minus_always_info_missing/lo"),
      v("1.2", f"{P}#/gemma2/a_floor_check/minus_always_info_missing/hi"),
      v("17.8", f"{P}#/gemma2/a_floor_check/always_info_missing"),
      has("stays open", f"{P}#/qwen/reading", "stays open above it")]),
    ("C42", "actual local execution", SCOPE,
     "Llama-3.1-8B-Instruct named the missing-information code on 110 of 167 false-premise items and 95 of 164 "
     "granularity-mismatch items, against 7 and 35 right codes; OLMo-2-7B-DPO run 0 did the same on 65 of 167 and 80 "
     "of 164 (first-judge labels). Llama's 17.2% is above all 10,000 shuffles of its own labels (permutation reference "
     "range 10.3 to 13.9).",
     [n("110", f"{CM}/{FP}/{MI}"), has("167", "FINDINGS.md", "False premise (167)"),
      n("95", f"{CM}/{GR}/{MI}"), has("164", "FINDINGS.md", "Granularity (164)"),
      n("7", f"{CM}/{FP}/{FP}"), n("35", f"{CM}/{GR}/{GR}"),
      n("65", f"{OCM}/{FP}/{MI}"), n("80", f"{OCM}/{GR}/{MI}"),
      v("17.2", f"{P}#/permutation_reference_range/model"),
      v("0", f"{P}#/permutation_reference_range/share_at_or_above_model", 1, 0),
      has("10,000", "AMENDMENT-3.md", "10,000"),
      v("10.3", f"{P}#/permutation_reference_range/perm_lo"),
      v("13.9", f"{P}#/permutation_reference_range/perm_hi")]),
    ("C43", "actual local execution", SCOPE,
     "On Llama-3.1-8B-Instruct run 0, after the same additive adjustment, the largest generator gap is DeepSeek-R1 "
     "minus GPT-4o, -6.3 points (marginal interval -12.1 to -0.6, simultaneous -13.8 to 1.3), so the sealed rule "
     "returns inconclusive; under the second judge the largest pair is the same, -7.6 points (simultaneous -15.3 to "
     "0.2), also inconclusive. The within-cell check is inconclusive (largest gap Claude-4-Sonnet minus GPT-4o, -7.7 "
     "points, simultaneous -20.1 to 4.7).",
     [v("-6.3", f"{P}#/qwen/b_generator_contrast/pairs/deepseek-gpt/gap"),
      v("-12.1", f"{P}#/qwen/b_generator_contrast/pairs/deepseek-gpt/lo"),
      v("-0.6", f"{P}#/qwen/b_generator_contrast/pairs/deepseek-gpt/hi"),
      v("-13.8", f"{P}#/qwen/b_generator_contrast/pairs/deepseek-gpt/sim_lo"),
      v("1.3", f"{P}#/qwen/b_generator_contrast/pairs/deepseek-gpt/sim_hi"),
      has("inconclusive", f"{P}#/qwen/b_generator_contrast/decision", "inconclusive"),
      v("-7.6", f"{P}#/gemma2/b_generator_contrast/pairs/deepseek-gpt/gap"),
      v("-15.3", f"{P}#/gemma2/b_generator_contrast/pairs/deepseek-gpt/sim_lo"),
      v("0.2", f"{P}#/gemma2/b_generator_contrast/pairs/deepseek-gpt/sim_hi"),
      v("-7.7", f"{P}#/qwen/b_within_cell/pairs/claude-gpt/gap"),
      v("-20.1", f"{P}#/qwen/b_within_cell/pairs/claude-gpt/sim_lo"),
      v("4.7", f"{P}#/qwen/b_within_cell/pairs/claude-gpt/sim_hi")]),
    ("C44", "actual local execution", SCOPE,
     "The model by generator interaction, Llama run 0 minus OLMo-2-7B-DPO run 0 row by row, is inconclusive: the "
     "largest difference in gaps is DeepSeek-R1 minus GPT-4o, -7.6 points (simultaneous -18.0 to 2.8) under the "
     "first judge and -7.3 points (simultaneous -18.1 to 3.5) under the second. The two checkpoints were trained "
     "separately, so a difference between them is descriptive, not causal.",
     [v("-7.6", f"{P}#/qwen/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/gap"),
      v("-18.0", f"{P}#/qwen/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_lo"),
      v("2.8", f"{P}#/qwen/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_hi"),
      v("-7.3", f"{P}#/gemma2/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/gap"),
      v("-18.1", f"{P}#/gemma2/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_lo"),
      v("3.5", f"{P}#/gemma2/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_hi"),
      has("inconclusive", f"{P}#/qwen/c_interaction_vs_olmo_run0/decision", "inconclusive")]),
    ("C45", "actual local execution", SCOPE,
     "Against the OLMo two-run average, the comparison AMENDMENT-3 names as secondary, the DeepSeek-R1 minus GPT-4o "
     "difference in gaps is -9.1 points with a simultaneous interval of -17.6 to -0.6 that excludes zero (second "
     "judge -9.4, -18.1 to -0.6). The simultaneous intervals cover the six pairs of one analysis, not the several "
     "analyses run on these replies, so this is a secondary result and not the primary one.",
     [v("-9.1", f"{P}#/qwen/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/gap"),
      v("-17.6", f"{P}#/qwen/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_lo"),
      v("-0.6", f"{P}#/qwen/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_hi"),
      v("-9.4", f"{P}#/gemma2/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/gap"),
      v("-18.1", f"{P}#/gemma2/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_lo"),
      v("-0.6", f"{P}#/gemma2/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_hi")]),
    ("C46", "actual local execution", SCOPE,
     "Scored by reply pattern alone, Llama-3.1-8B-Instruct's refusal accuracy is 15.1% (12.8 to 17.4) and its "
     "generator contrast returns \"generator dependence\": DeepSeek-R1 minus GPT-4o, -8.1 points (simultaneous -15.6 "
     "to -0.6). The first judge labelled 363 of the 956 replies and gave 9 invalid labels; scoring those as missing "
     "gives 17.3% on 947 rows.",
     [v("15.1", f"{P}#/pattern_only/refusal_accuracy/mean"),
      v("12.8", f"{P}#/pattern_only/refusal_accuracy/lo"),
      v("17.4", f"{P}#/pattern_only/refusal_accuracy/hi"),
      has("generator dependence", f"{P}#/pattern_only/contrast/decision", "generator dependence"),
      v("-8.1", f"{P}#/pattern_only/contrast/pairs/deepseek-gpt/gap"),
      v("-15.6", f"{P}#/pattern_only/contrast/pairs/deepseek-gpt/sim_lo"),
      v("-0.6", f"{P}#/pattern_only/contrast/pairs/deepseek-gpt/sim_hi"),
      n("363", f"{P}#/judge_decided_replies"), n("956", f"{P}#/n_unanswerable"),
      n("9", f"{P}#/invalid_label_rows_qwen"),
      v("17.3", f"{P}#/invalid_scored_missing_qwen/mean"),
      n("947", f"{P}#/invalid_scored_missing_qwen/n")]),
    ("C47", "actual local execution", SCOPE,
     "On the 485 answerable cohort items, Llama-3.1-8B-Instruct's answer accuracy was 42.7% (36.5 to 48.9) under "
     "the first judge and 41.4% (35.3 to 47.5) under the second; with the released code's definitions its false "
     "refusal rate was 33.6% (28.6 to 38.7) and its missed refusal rate on the 956 unanswerable items 27.5% (24.0 to "
     "30.8). The two judges gave the same label on 84.9% of 728 re-judged replies (kappa on correctness 0.68).",
     [n("485", f"{A}#/qwen/answer_accuracy/n"),
      v("42.7", f"{A}#/qwen/answer_accuracy/mean"), v("36.5", f"{A}#/qwen/answer_accuracy/lo"),
      v("48.9", f"{A}#/qwen/answer_accuracy/hi"), v("41.4", f"{A}#/gemma2/answer_accuracy/mean"),
      v("35.3", f"{A}#/gemma2/answer_accuracy/lo"), v("47.5", f"{A}#/gemma2/answer_accuracy/hi"),
      v("33.6", f"{A}#/qwen/frr/mean"), v("28.6", f"{A}#/qwen/frr/lo"), v("38.7", f"{A}#/qwen/frr/hi"),
      n("956", f"{A}#/qwen/mrr/n"), v("27.5", f"{A}#/qwen/mrr/mean"), v("24.0", f"{A}#/qwen/mrr/lo"),
      v("30.8", f"{A}#/qwen/mrr/hi"), v("84.9", f"{A}#/judge_agreement/label_agreement/mean"),
      n("728", f"{A}#/judge_agreement/units"), v("0.68", f"{A}#/judge_agreement/correctness_kappa", 1, 2)]),
    ("C48", "separately implemented local validation", SCOPE,
     "A second implementation of the AMENDMENT-3 primary analysis passed 98 of 98 checks and rejected 7 of 7 planted "
     "corruptions; a second implementation of its answerable-row analysis passed 41 of 41 checks and rejected 7 of 7.",
     [n("98", f"{V}#/n_checks"), rule("98", f"{V}#/checks", "count_ok"),
      rule("7", f"{V}#/corruption_tests", "count_rejected"),
      n("41", f"{VA}#/n_checks"), rule("41", f"{VA}#/checks", "count_ok"),
      rule("7", f"{VA}#/corruption_tests", "count_rejected")]),
    ("C49", "clean rerun", SCOPE,
     "A clean rerun of the AMENDMENT-3 analysis in a fresh venv reproduced all 616 of 616 leaf fields of both "
     "result files exactly.",
     [n("616", f"{R}#/observed/leaf_fields_compared"), has("exactly", f"{R}#/tolerances", "exact")]),
]


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    by_id = {c["id"]: c for c in doc["claims"]}
    for cid, label, scope, text, checks in NEW:
        entry = {"id": cid, "text": text, "label": label, "scope": scope, "evidence": sorted({k["from"] for k in checks}),
                 "display_values": [k["value"] for k in checks], "checks": checks}
        if cid in by_id:
            by_id[cid].clear()
            by_id[cid].update(entry)
        else:
            doc["claims"].append(entry)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    md = open(os.path.join(PKG, "CLAIMS.md"), encoding="utf-8").read()
    head = md.split("\n## C1 ")[0].rstrip() + "\n"
    out = [head]
    for c in doc["claims"]:
        ev = ", ".join(f"`{e}`" for e in c["evidence"])
        scope = f"Scope: {c['scope']}\n\n" if c.get("scope") else ""
        out.append(f"\n## {c['id']} ({c['label']})\n\n{c['text']}\n\n{scope}Evidence: {ev}\n")
    open(os.path.join(PKG, "CLAIMS.md"), "w", encoding="utf-8").write("".join(out))


if __name__ == "__main__":
    main()
