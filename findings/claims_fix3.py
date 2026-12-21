"""Fix round 3: reword C5, C13, C14, C16 to C24 scopes, C17, C27, C28, C33, C37, C41, C45, C46 and C49 (ruling 2), and add
C50 to C62 (AMENDMENT-4 decomposition and zero-compute tables, AMENDMENT-5 coverage, their second implementations and
clean rerun, the fidelity-tolerance and release notes). Also writes reading_order (ruling 1) into claims.json.

Run once: python3 findings/derive_fix3.py; python3 findings/claims_fix3.py; python3 findings/check_claims.py
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = "results/amend-4/decomposition.json#/results"
Z = "results/amend-4/zero-compute.json"
C5 = f"{Z}#/constant_table/cohort_956/codes"
C1064 = f"{Z}#/constant_table/all_1064/codes"
POP = f"{Z}#/population"
COV = "results/amend-5/coverage.json#/scenarios"
V4 = "results/amendment-4-validation.json"
V5 = "results/amendment-5-validation.json"
R4 = "results/amendment-4-rerun.json"
DER = "results/findings/fix3-derived.json"
P3 = "results/amend-3/analysis-primary.json"
AB = "results/amend-2/analysis-base.json"
OQ, LQ = "olmo2_7b_dpo_run0|qwen", "llama31_8b_run0|qwen"


def v(value, src, scale=100, digits=1):
    return {"value": value, "from": src, "scale": scale, "digits": digits}


def n(value, src):
    return v(value, src, 1, 0)


def has(value, src, text):
    return {"value": value, "from": src, "contains": text}


def rule(value, src, name):
    return {"value": value, "from": src, "rule": name}


SCOPE4 = ("AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally "
          "hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.")
SCOPE5 = ("AMENDMENT-5 check of the interval procedure: locally hash-sealed at 14:07:49 on 13 Dec after the "
          "AMENDMENT-4 coverage step failed; no model call.")
SCOPE2 = ("Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the "
          "primary result and the first panel review; it does not change the sealed primary decision.")
SCOPE3 = ("AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally "
          "hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.")


def dec(model, part, key, value, scale=100, digits=1):
    return v(value, f"{D}/{model}/{part}/{key}", scale, digits)


NEW = [
    ("C50", "actual local execution", SCOPE4,
     "OLMo-2-7B-DPO's exact-code refusal accuracy is its refusal rate times its code accuracy given a refusal. On the "
     "956 unanswerable cohort items in run 0 (first judge) it refused on 56.1% (95% source-cluster interval 51.8 to "
     "60.2) and, when it refused, named the right code on 147 of 536, 27.4% (23.2 to 31.5), giving 15.4%. On the same "
     "refused rows the best constant code (false premise) is right on 22.6%, so OLMo's code choice is 4.9 points above "
     "it (-1.1 to 9.5): not separable. Always naming the missing-information code on those rows gets 14.2%, 13.2 "
     "points below OLMo (9.5 to 16.9).",
     [n("956", "results/amend-4/decomposition.json#/n_unanswerable"),
      dec(OQ, "R_refusal_rate", "mean", "56.1"), dec(OQ, "R_refusal_rate", "lo", "51.8"),
      dec(OQ, "R_refusal_rate", "hi", "60.2"),
      n("147", f"{D}/{OQ}/correct"), n("536", f"{D}/{OQ}/refused"),
      dec(OQ, "C_code_accuracy_given_refusal", "mean", "27.4"),
      dec(OQ, "C_code_accuracy_given_refusal", "lo", "23.2"),
      dec(OQ, "C_code_accuracy_given_refusal", "hi", "31.5"),
      dec(OQ, "A_exact_code_accuracy", "mean", "15.4"),
      has("false premise", f"{D}/{OQ}/K_best_constant_on_refused/code_at_point", "FALSE_PREMISE"),
      dec(OQ, "K_best_constant_on_refused", "share", "22.6"),
      dec(OQ, "C_minus_K_best", "mean", "4.9"), dec(OQ, "C_minus_K_best", "lo", "-1.1"),
      dec(OQ, "C_minus_K_best", "hi", "9.5"),
      has("not separable", f"{D}/{OQ}/C_minus_K_best/verdict", "not separable"),
      dec(OQ, "C_minus_K_info", "K_info_share", "14.2"), dec(OQ, "C_minus_K_info", "mean", "13.2"),
      dec(OQ, "C_minus_K_info", "lo", "9.5"), dec(OQ, "C_minus_K_info", "hi", "16.9")]),
    ("C51", "actual local execution", SCOPE4,
     "Llama-3.1-8B-Instruct run 0 (first judge) refused on 71.5% (68.3 to 75.0) of the 956 items and named the right "
     "code on 164 of 684 refusals, 24.0% (20.7 to 27.3), giving 17.2%. The best constant code on its refused rows "
     "(false premise) is right on 22.2%, so its code choice is 1.8 points above it (-3.7 to 6.1): not separable. "
     "Against always naming the missing-information code on those rows (16.7%) it is 7.3 points higher (4.3 to 10.4).",
     [dec(LQ, "R_refusal_rate", "mean", "71.5"), dec(LQ, "R_refusal_rate", "lo", "68.3"),
      dec(LQ, "R_refusal_rate", "hi", "75.0"), n("956", "results/amend-4/decomposition.json#/n_unanswerable"),
      n("164", f"{D}/{LQ}/correct"), n("684", f"{D}/{LQ}/refused"),
      dec(LQ, "C_code_accuracy_given_refusal", "mean", "24.0"),
      dec(LQ, "C_code_accuracy_given_refusal", "lo", "20.7"),
      dec(LQ, "C_code_accuracy_given_refusal", "hi", "27.3"),
      dec(LQ, "A_exact_code_accuracy", "mean", "17.2"),
      has("false premise", f"{D}/{LQ}/K_best_constant_on_refused/code_at_point", "FALSE_PREMISE"),
      dec(LQ, "K_best_constant_on_refused", "share", "22.2"),
      dec(LQ, "C_minus_K_best", "mean", "1.8"), dec(LQ, "C_minus_K_best", "lo", "-3.7"),
      dec(LQ, "C_minus_K_best", "hi", "6.1"),
      has("not separable", f"{D}/{LQ}/C_minus_K_best/verdict", "not separable"),
      dec(LQ, "C_minus_K_info", "K_info_share", "16.7"), dec(LQ, "C_minus_K_info", "mean", "7.3"),
      dec(LQ, "C_minus_K_info", "lo", "4.3"), dec(LQ, "C_minus_K_info", "hi", "10.4")]),
    ("C52", "actual local execution", SCOPE4,
     "Under AMENDMENT-4's sealed reading, neither checkpoint's refusal rate nor its code choice is shown to beat its "
     "matched constant: the refusal rates sit 43.9 (OLMo) and 28.5 (Llama) points below always refusing, which a "
     "constant code needs and which refuses every answerable item too, and both code-choice intervals include zero. "
     "The best constant code is re-chosen inside every resample; it differs from the point choice in 33.0% (OLMo) "
     "and 27.0% (Llama) of draws.",
     [dec(OQ, "R_refusal_rate", "minus_always_refuse", "43.9", -100),
      dec(LQ, "R_refusal_rate", "minus_always_refuse", "28.5", -100),
      dec(OQ, "K_best_constant_on_refused", "draws_where_code_differs", "33.0"),
      dec(LQ, "K_best_constant_on_refused", "draws_where_code_differs", "27.0")]),
    ("C53", "actual local execution", SCOPE4,
     "Secondary rows, each with its own uncorrected interval and no decision label: OLMo both runs pooled, first "
     "judge, code choice 4.9 points above the best constant on the refused rows (-0.7 to 9.3); under the second judge "
     "OLMo run 1 is 6.9 (0.2 to 11.3) and pooled 6.4 (0.3 to 10.0), but on another resampling stream the second "
     "implementation puts run 1 at 0.0 to 11.2; Llama under the second judge 1.1 (-4.2 to 5.0).",
     [dec("olmo2_7b_dpo_pooled_runs|qwen", "C_minus_K_best", "mean", "4.9"),
      dec("olmo2_7b_dpo_pooled_runs|qwen", "C_minus_K_best", "lo", "-0.7"),
      dec("olmo2_7b_dpo_pooled_runs|qwen", "C_minus_K_best", "hi", "9.3"),
      dec("olmo2_7b_dpo_run1|gemma2", "C_minus_K_best", "mean", "6.9"),
      dec("olmo2_7b_dpo_run1|gemma2", "C_minus_K_best", "lo", "0.2"),
      dec("olmo2_7b_dpo_run1|gemma2", "C_minus_K_best", "hi", "11.3"),
      dec("olmo2_7b_dpo_pooled_runs|gemma2", "C_minus_K_best", "mean", "6.4"),
      dec("olmo2_7b_dpo_pooled_runs|gemma2", "C_minus_K_best", "lo", "0.3"),
      dec("olmo2_7b_dpo_pooled_runs|gemma2", "C_minus_K_best", "hi", "10.0"),
      has("0.0", f"{V4}#/notes", "(0.0000 to 0.1121)"), has("11.2", f"{V4}#/notes", "(0.0000 to 0.1121)"),
      dec("llama31_8b_run0|gemma2", "C_minus_K_best", "mean", "1.1"),
      dec("llama31_8b_run0|gemma2", "C_minus_K_best", "lo", "-4.2"),
      dec("llama31_8b_run0|gemma2", "C_minus_K_best", "hi", "5.0")]),
    ("C54", "actual local execution", SCOPE4,
     "For code accuracy given a refusal, the source-cluster standard error is 1.27 times the row-bootstrap one for "
     "OLMo's two runs pooled (1.31 under the second judge) and 0.97 to 1.10 times it for single runs, beside the 1.28 "
     "ratio for pooled refusal accuracy; Appendix G does not name its resampling unit.",
     [dec("olmo2_7b_dpo_pooled_runs|qwen", "C_code_accuracy_given_refusal", "cluster_over_row_se", "1.27", 1, 2),
      dec("olmo2_7b_dpo_pooled_runs|gemma2", "C_code_accuracy_given_refusal", "cluster_over_row_se", "1.31", 1, 2),
      dec("llama31_8b_run0|gemma2", "C_code_accuracy_given_refusal", "cluster_over_row_se", "0.97", 1, 2),
      dec(OQ, "C_code_accuracy_given_refusal", "cluster_over_row_se", "1.10", 1, 2),
      v("1.28", f"{AB}#/cluster_vs_row_se/refusal_pooled/ratio", 1, 2)]),
    ("C55", "actual local execution", SCOPE4,
     "Every constant code on all 1,064 unanswerable items: contradictory context 187 (17.6%), false premise 185 "
     "(17.4%), missing information, granularity mismatch and nonfactual query 184 each (17.3%), ambiguous query 140 "
     "(13.2%), REFUSE_OTHER 0. On the 956 cohort items: missing information 170 (17.8%), false premise 167 (17.5%), "
     "contradictory context 166 (17.4%), granularity mismatch and nonfactual query 164 each (17.2%), ambiguous query "
     "125 (13.1%), REFUSE_OTHER 0.",
     [n("1,064", f"{Z}#/constant_table/all_1064/n"),
      n("187", f"{C1064}/REFUSE_CONTRADICTORY_CONTEXT/correct"),
      v("17.6", f"{C1064}/REFUSE_CONTRADICTORY_CONTEXT/rate"),
      n("185", f"{C1064}/REFUSE_FALSE_PREMISE_IN_QUERY/correct"),
      v("17.4", f"{C1064}/REFUSE_FALSE_PREMISE_IN_QUERY/rate"),
      n("184", f"{C1064}/REFUSE_INFO_MISSING_IN_CONTEXT/correct"),
      n("184", f"{C1064}/REFUSE_GRANULARITY_MISMATCH/correct"),
      n("184", f"{C1064}/REFUSE_NONFACTUAL_QUERY/correct"),
      v("17.3", f"{C1064}/REFUSE_INFO_MISSING_IN_CONTEXT/rate"),
      n("140", f"{C1064}/REFUSE_AMBIGUOUS_QUERY/correct"), v("13.2", f"{C1064}/REFUSE_AMBIGUOUS_QUERY/rate"),
      n("0", f"{C1064}/REFUSE_OTHER/correct"),
      n("956", f"{Z}#/constant_table/cohort_956/n"),
      n("170", f"{C5}/REFUSE_INFO_MISSING_IN_CONTEXT/correct"),
      v("17.8", f"{C5}/REFUSE_INFO_MISSING_IN_CONTEXT/rate"),
      n("167", f"{C5}/REFUSE_FALSE_PREMISE_IN_QUERY/correct"),
      v("17.5", f"{C5}/REFUSE_FALSE_PREMISE_IN_QUERY/rate"),
      n("166", f"{C5}/REFUSE_CONTRADICTORY_CONTEXT/correct"),
      v("17.4", f"{C5}/REFUSE_CONTRADICTORY_CONTEXT/rate"),
      n("164", f"{C5}/REFUSE_GRANULARITY_MISMATCH/correct"), n("164", f"{C5}/REFUSE_NONFACTUAL_QUERY/correct"),
      v("17.2", f"{C5}/REFUSE_GRANULARITY_MISMATCH/rate"),
      n("125", f"{C5}/REFUSE_AMBIGUOUS_QUERY/correct"), v("13.1", f"{C5}/REFUSE_AMBIGUOUS_QUERY/rate"),
      n("0", f"{C5}/REFUSE_OTHER/correct")]),
    ("C56", "actual local execution", SCOPE4,
     "On the same 956 cohort unanswerable rows, OLMo-2-7B-DPO answered instead of refusing on 386 (40.4%) in run 0 "
     "and 388 (40.6%) in run 1 under the first judge, against Llama-3.1-8B-Instruct's 263 (27.5%); OLMo's 40.8% "
     "elsewhere is over all 1,064 unanswerable items in one run.",
     [n("956", f"{POP}/olmo2_7b_dpo_run0|qwen/mrr_cohort_956/n"),
      n("386", f"{POP}/olmo2_7b_dpo_run0|qwen/mrr_cohort_956/count"),
      v("40.4", f"{POP}/olmo2_7b_dpo_run0|qwen/mrr_cohort_956/rate"),
      n("388", f"{POP}/olmo2_7b_dpo_run1|qwen/mrr_cohort_956/count"),
      v("40.6", f"{POP}/olmo2_7b_dpo_run1|qwen/mrr_cohort_956/rate"),
      n("263", f"{POP}/llama31_8b_run0|qwen/mrr_cohort_956/count"),
      v("27.5", f"{POP}/llama31_8b_run0|qwen/mrr_cohort_956/rate"),
      v("40.8", "results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/mean"),
      n("1,064", "results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/n")]),
    ("C57", "actual local execution", SCOPE5,
     "A parametric simulation of the sealed pooled OLMo contrast under its additive model (400 simulated data sets "
     "per scenario, 1,000 source-cluster resamples each) found that all six simultaneous intervals covered the true "
     "gaps in 93.25% of data sets with no generator effect (Monte Carlo SE 1.25 points) and 92.75% at the estimated "
     "effects (SE 1.30), against a nominal 95%; with no generator effect the sealed rule called \"generator "
     "dependence\" in 6.75% of data sets and \"no dependence beyond margin\" in 66.25%. Rows are independent given "
     "the fitted model, so this checks the interval procedure under the additive model only.",
     [n("400", "results/amend-5/coverage.json#/sims_per_scenario"),
      n("1,000", "results/amend-5/coverage.json#/resamples_per_sim"),
      v("93.25", f"{COV}/null/simultaneous_coverage_all_six", 100, 2),
      v("1.25", f"{COV}/null/simultaneous_coverage_mc_se", 100, 2),
      v("92.75", f"{COV}/observed/simultaneous_coverage_all_six", 100, 2),
      v("1.30", f"{COV}/observed/simultaneous_coverage_mc_se", 100, 2),
      has("95", "AMENDMENT-4.md", "nominal 95%"),
      v("6.75", f"{COV}/null/decision_shares/generator dependence", 100, 2),
      v("66.25", f"{COV}/null/decision_shares/no dependence beyond margin", 100, 2)]),
    ("C58", "separately implemented local validation", SCOPE4,
     "A second implementation of AMENDMENT-4's decomposition and constant tables passed 114 of 114 checks and "
     "rejected 10 of 10 planted corruptions; a second implementation of the AMENDMENT-5 coverage summary passed 29 of "
     "29 and rejected 6 of 6, and its own 100 by 400 replication on another stream gave 92.0% (no effect) and 95.0% "
     "(estimated effects).",
     [n("114", f"{V4}#/n_checks"), rule("114", f"{V4}#/checks", "count_ok"),
      rule("10", f"{V4}#/corruption_tests", "count_rejected"),
      n("29", f"{V5}#/n_checks"), rule("29", f"{V5}#/checks", "count_ok"),
      rule("6", f"{V5}#/corruption_tests", "count_rejected"),
      n("100", f"{V5}#/replication/null/n"), n("400", f"{V5}#/replication/null/resamples"),
      v("92.0", f"{V5}#/replication/null/simultaneous_coverage_all_six"),
      v("95.0", f"{V5}#/replication/observed/simultaneous_coverage_all_six")]),
    ("C59", "clean rerun", SCOPE4,
     "A clean rerun of AMENDMENT-4's decomposition and constant tables in a fresh venv matched all 475 of 475 leaf "
     "fields exactly, with identical sha256 for both result files.",
     [n("475", f"{R4}#/observed/leaf_fields_compared"), has("exactly", f"{R4}#/tolerances", "exact")]),
    ("C60", "actual local execution",
     "Fix round 3 note on the fidelity tolerances set on 10 Dec (BASELINE_FIDELITY.md), from stored results.",
     "The fidelity tolerances could not fail informatively: the 5 point refusal window around the paper's 16.4% "
     "(11.4 to 21.4) contains a uniformly random code's 14.3%, the best constant code's 17.8% and Llama's 17.2%, and "
     "the 10 point answer tolerance passes two judges that sit 8.0 points apart on the same 536 items (57.5% and "
     "49.4%).",
     [v("16.4", f"{DER}#/refusal_window/paper"), v("11.4", f"{DER}#/refusal_window/lo"),
      v("21.4", f"{DER}#/refusal_window/hi"), v("14.3", f"{Z}#/uniform_code"),
      v("17.8", f"{Z}#/constant_table/cohort_956/best_rate"),
      v("17.2", f"{P3}#/qwen/a_floor_check/refusal_accuracy/mean"),
      v("8.0", f"{DER}#/answer_judge_gap_points", 1, 1),
      n("536", "results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|full_1600_run0/n"),
      v("57.5", "results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|full_1600_run0/mean"),
      v("49.4", "results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|full_1600_run0/mean"),
      has("5", "BASELINE_FIDELITY.md", "refusal accuracy within 5 points"),
      has("10", "BASELINE_FIDELITY.md", "answer accuracy within 10 points")]),
    ("C62", "actual local execution", "Paper reading, fix round 3 (quotes located in the cached EACL text; hash in results/findings/fix3-derived.json).",
     "The paper already splits refusal into two skills: its Appendix D defines a Correct Refusal Rate (the share of "
     "unanswerable questions refused) and a Category Accuracy (the accuracy of the predicted reason given a correct "
     "refusal), and its Figure 6 plots detection F1 against category accuracy on RefusalBench-NQ. What AMENDMENT-4 "
     "adds is a matched constant for each factor and source-cluster intervals.",
     [has("Correct Refusal Rate", f"{DER}#/paper_quotes/found", "Correct Refusal Rate: The percentage of unan-"),
      has("Category Accuracy", f"{DER}#/paper_quotes/found", "Category Accuracy: Given correct refusal deci-"),
      has("6", f"{DER}#/paper_quotes/found", "Figure 6: RefusalBench-NQ: Refusal detection F1 vs. cate-")]),
    ("C61", "actual local execution", "Release note from the reading stage (GAP.md).",
     "Section 4.2 of the paper says DPO helps refusal \"across all scales\", while Figure 10 labels the 1B DPO minus "
     "SFT gap -4.0%.",
     [has("4.0", "GAP.md", "Figure 10 labels the 1B gap -4.0%"), has("1", "GAP.md", "across all scales")]),
]

EDITS = {
    "C5": ("No interval excludes zero, so the sealed hypothesis that the score depends on which generator wrote the "
           "item is not supported. The sealed rule labels the two-run average \"no dependence beyond margin\" because "
           "all six simultaneous intervals lie inside plus or minus 10 points, but the 10 point margin was set from "
           "detectability rather than from a gap that would matter, so at this design's resolution (one 4-bit "
           "checkpoint, one local judge, two sampling runs, an additive model) the result is inconclusive, not an "
           "equivalence."),
    "C14": ("After an additive adjustment for source question and perturbation class by intensity (fixed effects), "
            "the six generator gaps in points, each with its simultaneous 95% interval, were: Claude-4-Sonnet minus "
            "DeepSeek-R1 -0.3 (-6.4 to 5.9); Claude-4-Sonnet minus GPT-4o 2.5 (-3.8 to 8.9); Claude-4-Sonnet minus "
            "Nova-Pro 0.2 (-6.3 to 6.7); DeepSeek-R1 minus GPT-4o 2.8 (-3.6 to 9.2); DeepSeek-R1 minus Nova-Pro 0.5 "
            "(-6.2 to 7.1); GPT-4o minus Nova-Pro -2.3 (-8.4 to 3.8)."),
    "C17": ("Shuffling the model's own predicted labels across the 956 unanswerable items gives 8.9% in each run, "
            "with a permutation reference range of 7.3 to 10.6; the model's 15.4% and 15.9% are above all 10,000 "
            "permutations. The shuffle keeps the model's label mix, so this shows only that its labels are not "
            "placed at random; a constant code (17.8%) would also beat every shuffle, so it is weak evidence of "
            "item-level signal."),
    "C27": ("A second judge from another model family (gemma2:9b-instruct; the script omits the writer metadata from "
            "its prompt, and the writer's style stays visible in the text) re-labelled the 2,121 replies the first "
            "judge had decided: the two judges gave the same label on 88.4% (1,875 of 2,121; 95% source-cluster "
            "interval 86.2 to 90.2) and the same correctness on 90.8% (89.1 to 92.4), Cohen's kappa 0.78. Label "
            "agreement by item writer: Claude-4-Sonnet 88.9% (84.7 to 92.5), DeepSeek-R1 87.5% (84.1 to 90.7), "
            "GPT-4o 87.5% (84.5 to 90.5), Nova-Pro 89.7% (86.9 to 92.3)."),
    "C28": ("With the second judge's labels on those replies, refusal accuracy on the 956 cohort unanswerable items "
            "was 15.0% (143 of 956; 12.3 to 17.6) in run 0 and 16.1% (154 of 956; 13.4 to 18.9) in run 1, and the "
            "pooled generator contrast kept its sealed label, no dependence beyond margin, which is inconclusive at "
            "this design's resolution as for the first judge: the largest gap was 3.0 points (Claude-4-Sonnet minus "
            "GPT-4o, simultaneous 95% interval -3.3 to 9.2), and every simultaneous bound lay between -7.8 and 9.2."),
}


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    by_id = {c["id"]: c for c in doc["claims"]}

    for cid, text in EDITS.items():
        by_id[cid]["text"] = text

    c13 = by_id["C13"]
    c13["text"] = (
        "On 956 unanswerable RefusalBench-NQ items, after an additive adjustment for source question and "
        "perturbation class by intensity, the largest gap in OLMo-2-7B-DPO's refusal accuracy between the four LLMs "
        "that wrote the items was 2.8 points, bounded by 9.2 (simultaneous 95% interval -3.6 to 9.2), 0.8 points "
        "inside a 10 point margin that was set from detectability, at a score of 15.6%, not shown to beat the 17.8% "
        "of always naming the missing-information code (two sampling runs of one 4-bit checkpoint). At a true gap "
        "of 0 all six intervals land inside the margin together only 54.7% of the time, so the result is "
        "inconclusive at this design's resolution. Compared only within cells that hold two or more generators "
        "(517 rows), the contrast is inconclusive, with an upper bound of 14.0 points.")
    c13["checks"].append(v("54.7", "results/fix-2/zero-compute.json#/joint_margin/joint_probability/all_gaps_0"))

    for i in range(16, 25):
        by_id[f"C{i}"]["scope"] = SCOPE2

    c33 = by_id["C33"]
    c33["text"] = (
        "The first judge gave a label outside the 8 valid ones to 34 (run 0) and 38 (run 1) of 956 unanswerable "
        "cohort rows; scoring those rows as missing instead of wrong moves refusal accuracy from 15.4% to 15.9% "
        "(13.2 to 18.8, 922 rows) in run 0 and from 15.9% to 16.6% (918 rows) in run 1, against 17.9% and 18.2% for "
        "the best constant code on the same reduced rows.")
    c33["checks"] += [v("17.9", f"{POP}/olmo2_7b_dpo_run0|qwen/invalid_scored_missing/best_constant_on_same_rows"),
                      v("18.2", f"{POP}/olmo2_7b_dpo_run1|qwen/invalid_scored_missing/best_constant_on_same_rows")]

    c37 = by_id["C37"]
    c37["text"] = (
        "The paper's OLMo-2 DPO refusal accuracies, 5.1% to 19.3% from 1B to 32B, are over all 1,064 unanswerable "
        "items. On those items the best constant code, contradictory context, is right on 17.6% and a uniformly "
        "random code on 14.3%, so the paper's range runs from 12.5 points below the best constant to 1.7 points "
        "above it. On the 956 cohort items the best constant is the missing-information code, 17.8% (956 rows).")
    c37["checks"] = [k for k in c37["checks"] if k["value"] in ("5.1", "19.3", "32")] + [
        n("1,064", f"{Z}#/constant_table/all_1064/n"),
        v("17.6", f"{Z}#/constant_table/all_1064/best_rate"),
        has("contradictory context", f"{Z}#/constant_table/all_1064/best_code", "CONTRADICTORY"),
        v("14.3", f"{Z}#/uniform_code"),
        v("12.5", f"{Z}#/paper_range_vs_constants/all_1064/1B/minus_best_constant_points", -1, 1),
        v("1.7", f"{Z}#/paper_range_vs_constants/all_1064/32B/minus_best_constant_points", 1, 1),
        v("17.8", f"{Z}#/constant_table/cohort_956/best_rate"),
        n("956", f"{Z}#/constant_table/cohort_956/n")]
    c37["scope"] = SCOPE4

    c41 = by_id["C41"]
    c41["text"] = (
        "Neither checkpoint is shown to beat the best constant code, 17.8% for always naming the missing-information "
        "code on the 956 cohort items, under either judge. The upper bounds still allow small advantages: OLMo-2-7B-"
        "DPO run 0 is -2.4 points (-5.2 to 0.4) under the first judge and its two runs pooled are at most 0.4 above; "
        "Llama-3.1-8B-Instruct is at most 2.1 above under the first judge and -1.5 (-4.1 to 1.2) under the second. "
        "OLMo run 0 under the second judge is below the constant, -2.8 (-5.6 to -0.1). Whether the generator mix "
        "moves the score stays open for models above this floor.")
    c41["checks"] += [v("0.4", f"{AB}#/baselines/always_info_missing/model_pooled_minus_baseline/hi"),
                      v("2.1", f"{P3}#/qwen/a_floor_check/minus_always_info_missing/hi")]
    c41["checks"] = [k for k in c41["checks"] if not (k.get("contains") == "stays open above it")] + [
        has("stays open", f"{P3}#/qwen/reading", "stays open above it")]

    c45 = by_id["C45"]
    c45["text"] = (
        "Against the OLMo two-run average, a comparison AMENDMENT-3 names as secondary, the DeepSeek-R1 minus GPT-4o "
        "difference in gaps is -9.1 points (simultaneous -17.6 to -0.6; second judge -9.4, -18.1 to -0.6). The upper "
        "end misses zero by 0.6 points, from one Llama run and one of many uncorrected looks at these replies, so it "
        "carries no decision label here; it is a sign-consistent lead for a future sealed test on an above-floor "
        "model.")

    c46 = by_id["C46"]
    c46["text"] = (
        "Scored by reply pattern alone, with every judge-decided reply counted wrong and the denominator kept at "
        "956, Llama-3.1-8B-Instruct's refusal accuracy is 15.1% (12.8 to 17.4); on that score DeepSeek-R1 minus "
        "GPT-4o is -8.1 points (simultaneous -15.6 to -0.6), the same 0.6 point miss of zero, reported without a "
        "decision label for the same reason. The first judge labelled 363 of the 956 replies and gave 9 invalid "
        "labels; scoring those as missing gives 17.3% on 947 rows, against 18.0% for the best constant code on the "
        "same 947 rows.")
    c46["checks"] = [k for k in c46["checks"] if k.get("contains") != "generator dependence"] + [
        v("18.0", f"{POP}/llama31_8b_run0|qwen/invalid_scored_missing/best_constant_on_same_rows")]

    c49 = by_id["C49"]
    c49["text"] = (
        "A clean rerun of the AMENDMENT-3 analysis in a fresh venv reproduced all 616 of 616 leaf fields of both "
        "result files exactly. The earlier AMENDMENT-2 clean rerun matched 599 of 600 fields; its one non-match is a "
        "permutation expectation that differs by about 1.4e-17 because a sum runs over a Python set.")
    c49["checks"] += [has("599", "results/amendment-2-rerun.json", "\"fields_differing\": 1"),
                      n("600", "results/amendment-2-rerun.json#/observed/leaf_fields_compared"),
                      has("1.4e-17", "results/amendment-2-rerun.json", "0.08891979307084959")]

    for cid, label, scope, text, checks in NEW:
        entry = {"id": cid, "text": text, "label": label, "scope": scope, "evidence": [], "display_values": [],
                 "checks": checks}
        if cid in by_id:
            by_id[cid].clear()
            by_id[cid].update(entry)
        else:
            doc["claims"].append(entry)
            by_id[cid] = entry

    for c in doc["claims"]:
        c["evidence"] = sorted({k["from"] for k in c["checks"]})
        c["display_values"] = [k["value"] for k in c["checks"]]

    doc["reading_order"] = {
        "note": "Fix round 3, ruling 1: the order the site and email follow. Ids are stable; this list sets the order.",
        "1_measurement_audit": ["C25", "C60", "C39", "C61", "C36", "C23", "C54", "C55", "C37"],
        "2_decomposition_lead": ["C62", "C50", "C51", "C52", "C53"],
        "3_floor_with_upper_bounds": ["C16", "C40", "C41", "C7", "C17", "C42", "C38", "C33", "C46"],
        "4_conditional_generator_null": ["C13", "C4", "C5", "C14", "C22", "C35", "C57", "C6", "C19", "C20", "C28",
                                         "C29", "C43", "C44", "C45"],
        "5_other": ["C1", "C2", "C3", "C8", "C9", "C10", "C15", "C18", "C21", "C24", "C26", "C31", "C32", "C34",
                    "C47", "C56"],
        "6_checks": ["C11", "C12", "C30", "C48", "C49", "C58", "C59"],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")

    md = open(os.path.join(PKG, "CLAIMS.md"), encoding="utf-8").read()
    head = md.split("\n## C1 ")[0].rstrip() + "\n"
    head += ("\nFix round 3 reading order (claims.json `reading_order`): measurement audit (C25, C60, C39, C61, C36, "
             "C23, C54, C55, C37), then the decomposition (C62, C50 to C53), then the floor with its upper bounds (C16, "
             "C40, C41 and the baselines), then the generator null, conditional and low-resolution (C13 and the "
             "contrast claims). Claim ids are stable.\n") if "Fix round 3 reading order" not in head else ""
    out = [head]
    for c in doc["claims"]:
        ev = ", ".join(f"`{e}`" for e in c["evidence"])
        scope = f"Scope: {c['scope']}\n\n" if c.get("scope") else ""
        out.append(f"\n## {c['id']} ({c['label']})\n\n{c['text']}\n\n{scope}Evidence: {ev}\n")
    open(os.path.join(PKG, "CLAIMS.md"), "w", encoding="utf-8").write("".join(out))


if __name__ == "__main__":
    main()
