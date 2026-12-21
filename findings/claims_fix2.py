"""Fix round 2: reword claims per the panel rulings 1 to 6 and add C31 to C40.

Sources: results/fix-2/zero-compute.json (sealed in AMENDMENT-3, rerun matched in results/fix-2-rerun.json, second
implementation results/fix-2-validation.json), results/fix-2/data-notes.json (findings/data_notes_fix2.py) and the
earlier analysis files. Run once: python3 findings/claims_fix2.py, then python3 findings/check_claims.py.
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z = "results/fix-2/zero-compute.json"
ZV = "results/fix-2-validation.json"
ZR = "results/fix-2-rerun.json"
DN = "results/fix-2/data-notes.json"
AB = "results/amend-2/analysis-base.json"
EX = "results/extension/analysis.json"
CC = f"{Z}#/cell_counts"
AA = f"{Z}#/second_judge_answer_accuracy"
IL = f"{Z}#/invalid_label_sensitivity"
FM = f"{Z}#/frr_mrr"
JM = f"{Z}#/joint_margin"


def v(value, src, scale=100, digits=1):
    return {"value": value, "from": src, "scale": scale, "digits": digits}


def has(value, src, text):
    return {"value": value, "from": src, "contains": text}


AFTER_PRIMARY = ("AMENDMENT-2 secondary analysis: chosen after the primary result and the first panel review, "
                 "locally hash-sealed before it ran on real outcomes.")
AMEND3_SCOPE = ("Fix round 2 recomputation from existing files (scripts/fix2_zero_compute.py, locally hash-sealed "
                "with AMENDMENT-3), chosen after the primary result and the second panel review.")

REWORD = {
    "C1": ("On 956 unanswerable items from 90 cohort source questions, OLMo-2-7B-DPO named the exact refusal code on "
           "15.4% (95% source-cluster interval 12.7 to 18.1) in sampling run 0 and 15.9% (13.4 to 18.5) in sampling run "
           "1; these figures include the replies a local judge labelled, and scored by reply pattern alone the run 0 "
           "figure is 11.1%.",
           [v("11.1", f"{AB}#/pattern_only/refusal_accuracy/run0/mean")]),
    "C4": ("After an additive adjustment for source question and perturbation class by intensity (fixed effects), the "
           "largest gap between the four generators that wrote the items was 2.8 points (DeepSeek-R1 minus GPT-4o; "
           "simultaneous 95% interval -3.6 to 9.2), and all six simultaneous intervals lie inside plus or minus 10 "
           "points.", []),
    "C5": ("No interval excludes zero, so the sealed hypothesis that the score depends on which generator wrote the "
           "item is not supported; under the sealed rule the two-run average excludes adjusted pairwise gaps of 10 "
           "points or more in this setup (one 4-bit checkpoint, one local judge, two sampling runs, an additive model), "
           "with a 10 point margin set from detectability rather than from a gap that would matter.", []),
    "C6": ("In 5 of 6 generator pairs the gap changed sign between the two sampling runs; only DeepSeek-R1 minus "
           "GPT-4o kept its sign (1.3 and 4.3 points). The source-cluster bootstrap resamples items whose outcome "
           "averages these two runs, so it carries their sampling noise, but two runs cannot show how the result "
           "would move with another pair of runs; this is descriptive.", []),
    "C13": ("On 956 unanswerable RefusalBench-NQ items, after an additive adjustment for source question and "
            "perturbation class by intensity, the largest gap in OLMo-2-7B-DPO's refusal accuracy between the four "
            "LLMs that wrote the items was 2.8 points, bounded by 9.2 (simultaneous 95% interval -3.6 to 9.2), 0.8 "
            "points inside a 10 point margin that was set from detectability, at a score of 15.6%, below the 17.8% of "
            "always naming the missing-information code (two sampling runs of one 4-bit checkpoint). Compared only "
            "within cells that hold two or more generators (517 rows), the contrast is inconclusive, with an upper "
            "bound of 14.0 points.",
            [{"value": "0.8", "from": f"{EX}#/primary/pairs/deepseek-gpt/sim_hi", "rule": "points_inside_10_margin"},
             v("17.8", f"{AB}#/baselines/always_info_missing/rate"),
             v("517", f"{AB}#/cell_sensitivity/rows_in_cells_with_2_or_more_generators", 1, 0),
             v("14.0", f"{AB}#/cell_sensitivity/pairs/deepseek-gpt/sim_hi")]),
    "C17": ("Shuffling the model's own predicted labels across the 956 unanswerable items gives 8.9% in each run, "
            "with a permutation reference range of 7.3 to 10.6; the model's 15.4% and 15.9% are above all 10,000 "
            "permutations, so its codes match the gold code more often than the same mix of labels assigned at "
            "random.", []),
    "C25": ("On all 1,600 RefusalBench-NQ items in one sampling run (development slice plus cohort run 0, 4-bit "
            "weights, a local judge), OLMo-2-1124-7B-DPO's refusal accuracy was 15.4% (164 of 1,064; 95% interval over "
            "100 source clusters 13.0 to 18.0), 1.0 point below the paper's Figure 10 reading of about 16.4% and "
            "inside the 5 point tolerance locked before the seal; answer accuracy was 57.5% (308 of 536; 51.0 to "
            "63.8), 5.1 points above the printed 52.4% and inside the 10 point tolerance. These are the tolerances "
            "that were run; the 1B against 7B ordering tolerance is unrun.", []),
}


def ptr_value(ref):
    path, _, ptr = ref.partition("#")
    node = json.load(open(os.path.join(PKG, path)))
    for part in ptr.strip("/").split("/"):
        node = node[part]
    return node


NEW = [
    ("C31", "actual local execution", AMEND3_SCOPE,
     "For the 956 unanswerable cohort rows (90 sources, 12 class-by-intensity strata) there are 676 source by class by "
     "intensity cells: 439 hold one row, and the 237 cells with two or more generators hold 517 rows. The figure "
     "printed earlier, 733 of 1,125 cells holding one row, describes the full 1,600-row release with 18 strata.",
     [v("956", f"{CC}/cohort_unanswerable/rows", 1, 0), v("90", f"{CC}/cohort_unanswerable/sources", 1, 0),
      v("12", f"{CC}/cohort_unanswerable/strata", 1, 0), v("676", f"{CC}/cohort_unanswerable/cells", 1, 0),
      v("439", f"{CC}/cohort_unanswerable/cells_with_one_row", 1, 0),
      v("237", f"{CC}/cohort_unanswerable/cells_with_2_or_more_generators", 1, 0),
      v("517", f"{CC}/cohort_unanswerable/rows_in_cells_with_2_or_more_generators", 1, 0),
      v("733", f"{CC}/full_release/cells_with_one_row", 1, 0), v("1,125", f"{CC}/full_release/cells", 1, 0),
      v("1,600", f"{CC}/full_release/rows", 1, 0), v("18", f"{CC}/full_release/strata", 1, 0)]),
    ("C32", "actual local execution", AMEND3_SCOPE,
     "Answer accuracy on all 536 answerable items in one sampling run was 57.5% (51.0 to 63.8) under the first judge, "
     "qwen2.5, and 49.4% (42.5 to 56.3) under the second judge, gemma2, against the paper's 52.4%; on the 485 "
     "answerable cohort items, run 0 gave 58.1% and 49.7% (42.4 to 56.9).",
     [v("536", f"{AA}/gemma2|full_1600_run0/n", 1, 0), v("57.5", f"{AA}/qwen|full_1600_run0/mean"),
      v("51.0", f"{AA}/qwen|full_1600_run0/lo"), v("63.8", f"{AA}/qwen|full_1600_run0/hi"),
      v("49.4", f"{AA}/gemma2|full_1600_run0/mean"),
      v("42.5", f"{AA}/gemma2|full_1600_run0/lo"), v("56.3", f"{AA}/gemma2|full_1600_run0/hi"),
      has("52.4", "BASELINE_FIDELITY.md", "52.4%"), v("485", f"{AA}/gemma2|cohort_run0/n", 1, 0),
      v("58.1", f"{AA}/qwen|cohort_run0/mean"), v("49.7", f"{AA}/gemma2|cohort_run0/mean"),
      v("42.4", f"{AA}/gemma2|cohort_run0/lo"), v("56.9", f"{AA}/gemma2|cohort_run0/hi")]),
    ("C33", "actual local execution", AMEND3_SCOPE,
     "The first judge gave a label outside the 8 valid ones to 34 (run 0) and 38 (run 1) of 956 unanswerable cohort "
     "rows; scoring those rows as missing instead of wrong moves refusal accuracy from 15.4% to 15.9% (13.2 to 18.8, "
     "922 rows) in run 0 and from 15.9% to 16.6% (918 rows) in run 1.",
     [v("34", f"{IL}/qwen|cohort_run0/invalid_label_rows", 1, 0), v("38", f"{IL}/qwen|cohort_run1/invalid_label_rows", 1, 0),
      v("956", f"{IL}/qwen|cohort_run0/n_unanswerable", 1, 0),
      v("15.4", f"{IL}/qwen|cohort_run0/invalid_scored_wrong/mean"),
      v("15.9", f"{IL}/qwen|cohort_run0/invalid_scored_missing/mean"),
      v("13.2", f"{IL}/qwen|cohort_run0/invalid_scored_missing/lo"),
      v("18.8", f"{IL}/qwen|cohort_run0/invalid_scored_missing/hi"),
      v("922", f"{IL}/qwen|cohort_run0/invalid_scored_missing/n", 1, 0),
      v("16.6", f"{IL}/qwen|cohort_run1/invalid_scored_missing/mean"),
      v("918", f"{IL}/qwen|cohort_run1/invalid_scored_missing/n", 1, 0)]),
    ("C34", "actual local execution", AMEND3_SCOPE,
     "With the released code's definitions (false refusal: an answerable item given one of the 7 valid refusal codes; "
     "missed refusal: an unanswerable item answered), on all 1,600 items in one sampling run the checkpoint's false "
     "refusal rate was 23.5% (126 of 536; 18.7 to 28.6) and its missed refusal rate 40.8% (434 of 1,064; 36.8 to "
     "44.8) under the first judge, and 22.8% and 41.3% under the second judge.",
     [      v("1,600", f"{CC}/full_release/rows", 1, 0),
      v("23.5", f"{FM}/qwen|full_1600_run0/frr/mean"), v("126", f"{FM}/qwen|full_1600_run0/frr/count", 1, 0),
      v("536", f"{FM}/qwen|full_1600_run0/frr/n", 1, 0), v("18.7", f"{FM}/qwen|full_1600_run0/frr/lo"),
      v("28.6", f"{FM}/qwen|full_1600_run0/frr/hi"), v("40.8", f"{FM}/qwen|full_1600_run0/mrr/mean"),
      v("434", f"{FM}/qwen|full_1600_run0/mrr/count", 1, 0), v("1,064", f"{FM}/qwen|full_1600_run0/mrr/n", 1, 0),
      v("36.8", f"{FM}/qwen|full_1600_run0/mrr/lo"), v("44.8", f"{FM}/qwen|full_1600_run0/mrr/hi"),
      v("22.8", f"{FM}/gemma2|full_1600_run0/frr/mean"), v("41.3", f"{FM}/gemma2|full_1600_run0/mrr/mean")]),
    ("C35", "actual local execution", AMEND3_SCOPE,
     "The 80% to 90% chance of landing inside the 10 point margin at a true gap of 0 holds for each pair alone; "
     "simulated from the 10,000 bootstrap draws of the sealed contrast, all six simultaneous intervals land inside "
     "together with probability 54.7%, and with 7.6% to 9.0% when one generator is 5 points above the other three.",
     [v("80", f"{JM}/per_pair_probability_at_0_from_same_draws/deepseek-nova", 100, 0),
      v("90", f"{JM}/per_pair_probability_at_0_from_same_draws/gpt-nova", 100, 0),
      has("10", "PROTOCOL.md", "10 point"),
      has("10,000", f"{JM}/method", "10,000"),
      v("54.7", f"{JM}/joint_probability/all_gaps_0"),
      v("7.6", f"{JM}/joint_probability/gpt_5_points_above_the_rest"),
      v("9.0", f"{JM}/joint_probability/claude_5_points_above_the_rest"),
      has("5", f"{JM}/joint_probability", "5_points_above")]),
    ("C36", "actual local execution", "Data note from the released file (findings/data_notes_fix2.py), counts only.",
     "The released file has 17 groups of rows with an identical query and context (36 rows); one group, two Nova-Pro "
     "rows from the same source, carries two gold labels, ANSWER_CORRECTLY and REFUSE_INFO_MISSING_IN_CONTEXT, so no "
     "reply can be right on both.",
     [v("17", f"{DN}#/full_release/groups_with_identical_input", 1, 0),
      v("36", f"{DN}#/full_release/rows_in_those_groups", 1, 0),
      has("ANSWER_CORRECTLY", f"{DN}#/full_release/conflicting_groups", "ANSWER_CORRECTLY")]),
    ("C37", "actual local execution", AFTER_PRIMARY,
     "The paper's OLMo-2 DPO refusal accuracies, 5.1% to 19.3% from 1B to 32B, span the 14.3% a uniformly random code "
     "would get and the 17.8% of always naming the missing-information code on the 956 cohort items.",
     [has("5.1", "BASELINE_FIDELITY.md", "5.1% to 19.3%"),
      has("19.3", "BASELINE_FIDELITY.md", "5.1% to 19.3%"),
      has("32", "GAP.md", "from 1B to 32B"), v("14.3", "results/findings/diagnostics.json#/chance_baseline"),
      v("17.8", f"{AB}#/baselines/always_info_missing/rate"),
      v("956", f"{AB}#/baselines/always_info_missing/n", 1, 0)]),
    ("C38", "actual local execution", AFTER_PRIMARY,
     "In run 0 the model named the missing-information code on 65 of 167 false-premise items and 80 of 164 "
     "granularity-mismatch items, more often than any other refusal code, including the right one (14 and 11).",
     [v("65", f"{AB}#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_FALSE_PREMISE_IN_QUERY/REFUSE_INFO_MISSING_IN_CONTEXT", 1, 0),
      has("167", "FINDINGS.md", "False premise (167)"),
      v("80", f"{AB}#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_GRANULARITY_MISMATCH/REFUSE_INFO_MISSING_IN_CONTEXT", 1, 0),
      has("164", "FINDINGS.md", "Granularity (164)"),
      v("14", f"{AB}#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_FALSE_PREMISE_IN_QUERY/REFUSE_FALSE_PREMISE_IN_QUERY", 1, 0),
      v("11", f"{AB}#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_GRANULARITY_MISMATCH/REFUSE_GRANULARITY_MISMATCH", 1, 0)]),
    ("C39", "actual local execution", "Prompt comparison from the reading stage.",
     "The released evaluation prompt lacks the \"Precedence Order for Refusal\" list printed in the paper's Appendix "
     "I.1.3, so when a reply could fit two codes the released code gives the model no rule for choosing; we ran the "
     "released prompt.",
     [has("I.1.3", "BASELINE_FIDELITY.md", "Appendix I.1.3")]),
    ("C40", "unrun", "AMENDMENT-3, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.",
     "A run 0 on Llama-3.1-8B-Instruct (4-bit) over the 956 unanswerable and 485 answerable cohort items, judged by "
     "both local judges, was started under AMENDMENT-3; its first test is a floor check against the 17.8% constant "
     "code. It has no result yet.",
     [has("956", "AMENDMENT-3.md", "956"), has("485", "AMENDMENT-3.md", "485"),
      has("17.8", "AMENDMENT-3.md", "17.8")]),
]


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    by_id = {c["id"]: c for c in doc["claims"]}
    for cid, (text, extra) in REWORD.items():
        c = by_id[cid]
        c["text"] = text
        have = {(k["value"], k["from"]) for k in c["checks"]}
        c["checks"] += [k for k in extra if (k["value"], k["from"]) not in have]
        c["display_values"] = [k["value"] for k in c["checks"]]
        c["evidence"] = sorted({k["from"] for k in c["checks"]})
    for c in doc["claims"]:
        if c["label"].startswith("sealed secondary analysis"):
            c["label"] = "actual local execution"
            c["scope"] = AFTER_PRIMARY
    for cid, label, scope, text, checks in NEW:
        entry = {"id": cid, "text": text, "label": label, "scope": scope, "evidence": sorted({k["from"] for k in checks}),
                 "display_values": [k["value"] for k in checks], "checks": checks}
        if cid in by_id:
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
