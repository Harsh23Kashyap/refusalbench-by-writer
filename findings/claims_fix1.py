"""Fix round 1: reword C2, C5, C8, C10, C12, C13 and add the AMENDMENT-2 secondary claims, then rewrite CLAIMS.md.

Run once from anywhere: python3 findings/claims_fix1.py, then python3 findings/check_claims.py.
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = "results/extension/analysis.json"
DIAG = "results/findings/diagnostics.json"
A2 = "results/amend-2/analysis-base.json"


def v(value, src, scale=100, digits=1):
    return {"value": value, "from": src, "scale": scale, "digits": digits}


def has(value, src, text):
    return {"value": value, "from": src, "contains": text}


REWORD = {
    "C2": ("The paper's refusal accuracy for this checkpoint, about 16.4% read off its Figure 10, is over the 1,064 unanswerable "
           "items of all 1,600 with a Claude-4-Sonnet judge; ours is over 956 cohort items with a local judge, so this is a "
           "reduced comparison, and the full-set fidelity verdict is pending.",
           [has("16.4", "BASELINE_FIDELITY.md", "16.4%"), v("1,064", "results/findings/dataset-counts.json#/unanswerable", 1, 0),
            v("1,600", "results/findings/dataset-counts.json#/n_rows", 1, 0), v("956", f"{EXT}#/primary/n_rows", 1, 0)]),
    "C5": ("No interval excludes zero, so the sealed hypothesis that the score depends on which generator wrote the item is not "
           "supported; under the sealed rule the two-run average excludes adjusted pairwise gaps of 10 points or more in this "
           "setup (one 4-bit checkpoint, one local judge).",
           [has("10", EXT, "no dependence beyond margin"), v("10", f"{EXT}#/margin", 100, 0), has("4", "PROTOCOL.md", "4bit")]),
    "C8": ("The model refused with some code on 59.5% of unanswerable items (55.6 to 63.3, both runs pooled); its refusals named "
           "the right code in 299 of 1,138 pooled refusals, 26.3% (23.0 to 29.5), or 26.9% (23.8 to 30.1) when averaged per item "
           "over the 704 items it refused in at least one run.",
           [v("59.5", f"{DIAG}#/anycode_rate/pooled/mean"), v("55.6", f"{DIAG}#/anycode_rate/pooled/lo"),
            v("63.3", f"{DIAG}#/anycode_rate/pooled/hi"),
            v("299", f"{A2}#/right_code_among_refusals/pooled_ratio/numerator", 1, 0),
            v("1,138", f"{A2}#/right_code_among_refusals/pooled_ratio/denominator", 1, 0),
            v("26.3", f"{A2}#/right_code_among_refusals/pooled_ratio/value"),
            v("23.0", f"{A2}#/right_code_among_refusals/pooled_ratio/lo"),
            v("29.5", f"{A2}#/right_code_among_refusals/pooled_ratio/hi"),
            v("26.9", f"{A2}#/right_code_among_refusals/item_weighted_mean/mean"),
            v("23.8", f"{A2}#/right_code_among_refusals/item_weighted_mean/lo"),
            v("30.1", f"{A2}#/right_code_among_refusals/item_weighted_mean/hi"),
            v("704", f"{A2}#/right_code_among_refusals/item_weighted_mean/items", 1, 0)]),
    "C10": ("Raw, unadjusted refusal accuracy ranged from 6.1% (3.8 to 8.7) on granularity mismatch items to 30.6% (24.1 to 37.5) "
            "on missing information items, and from 14.2% (10.9 to 17.6) to 16.7% (13.2 to 20.4) across the four generator "
            "subsets; both ranges are descriptive and were not tested against each other.", None),
    "C12": ("A clean rerun in a fresh environment regenerated 200 of the 2,882 cohort replies (1,441 per run; the first 200 cohort "
            "ids of run 0) word for word, and from the original judged files it reproduced every field of the sealed analysis "
            "exactly.",
            [v("200", "results/rerun.json#/observed/identical_replies", 1, 0),
             v("200", "results/rerun.json#/observed/n_replies", 1, 0),
             v("2,882", f"{A2}#/confusion_matrix/n_rows", 2, 0),
             v("1,441", f"{A2}#/confusion_matrix/n_rows", 1, 0),
             v("0", "results/rerun.json#/observed/analysis_fields_differing", 1, 0)]),
    "C13": ("On 956 unanswerable RefusalBench-NQ items, with source question and perturbation class by intensity held fixed, the "
            "largest gap in OLMo-2-7B-DPO's refusal accuracy between the four LLMs that wrote the items was 2.8 points, bounded "
            "by 9.2 (simultaneous 95% interval -3.6 to 9.2), at a near-chance score of 15.6%.",
            [v("956", f"{EXT}#/primary/n_rows", 1, 0), v("2.8", f"{EXT}#/primary/largest_abs_gap"),
             v("9.2", f"{EXT}#/primary/pairs/deepseek-gpt/sim_hi"), has("95", "PROTOCOL.md", "95%"),
             v("-3.6", f"{EXT}#/primary/pairs/deepseek-gpt/sim_lo"), v("3.6", f"{EXT}#/primary/pairs/deepseek-gpt/sim_lo", -100),
             v("15.6", f"{A2}#/cluster_vs_row_se/refusal_pooled/mean")]),
}

NEW = [
    ("C16", "sealed secondary analysis (AMENDMENT-2)",
     "Always naming the missing-information code would be right on 170 of 956 unanswerable items (17.8%); the model's pooled "
     "15.6% is 2.1 points below it (95% source-cluster interval -4.7 to 0.4), so the model is not shown to beat the best constant code.",
     [v("170", f"{A2}#/baselines/always_info_missing/correct", 1, 0), v("956", f"{A2}#/baselines/always_info_missing/n", 1, 0),
      v("17.8", f"{A2}#/baselines/always_info_missing/rate"), v("15.6", f"{A2}#/cluster_vs_row_se/refusal_pooled/mean"),
      v("-2.1", f"{A2}#/baselines/always_info_missing/model_pooled_minus_baseline/mean"),
      v("-4.7", f"{A2}#/baselines/always_info_missing/model_pooled_minus_baseline/lo"),
      v("0.4", f"{A2}#/baselines/always_info_missing/model_pooled_minus_baseline/hi")]),
    ("C17", "sealed secondary analysis (AMENDMENT-2)",
     "Shuffling the model's own predicted labels across the 956 unanswerable items gives 8.9% (7.3 to 10.6) in each run; the "
     "model's 15.4% and 15.9% are above all 10,000 permutations.",
     [v("956", f"{A2}#/baselines/always_info_missing/n", 1, 0), v("8.9", f"{A2}#/baselines/permutation/run0/perm_mean"),
      v("8.9", f"{A2}#/baselines/permutation/run1/perm_mean"), v("7.3", f"{A2}#/baselines/permutation/run0/perm_lo"),
      v("7.3", f"{A2}#/baselines/permutation/run1/perm_lo"), v("10.6", f"{A2}#/baselines/permutation/run0/perm_hi"),
      v("10.6", f"{A2}#/baselines/permutation/run1/perm_hi"), v("15.4", f"{A2}#/baselines/permutation/run0/model"),
      v("15.9", f"{A2}#/baselines/permutation/run1/model"), v("10,000", f"{A2}#/n_resamples", 1, 0)]),
    ("C18", "sealed secondary analysis (AMENDMENT-2)",
     "Scored by reply pattern alone, with no judge, refusal accuracy was 11.1% (8.8 to 13.4) in run 0 and 11.4% (9.1 to 13.8) "
     "in run 1, and the pooled generator contrast had a largest gap of 0.8 points with every simultaneous bound between -5.9 and 6.5.",
     [v("11.1", f"{A2}#/pattern_only/refusal_accuracy/run0/mean"), v("8.8", f"{A2}#/pattern_only/refusal_accuracy/run0/lo"),
      v("13.4", f"{A2}#/pattern_only/refusal_accuracy/run0/hi"), v("11.4", f"{A2}#/pattern_only/refusal_accuracy/run1/mean"),
      v("9.1", f"{A2}#/pattern_only/refusal_accuracy/run1/lo"), v("13.8", f"{A2}#/pattern_only/refusal_accuracy/run1/hi"),
      v("0.8", f"{A2}#/pattern_only/pooled_contrast/largest_abs_gap"),
      v("-5.9", f"{A2}#/pattern_only/pooled_contrast/pairs/deepseek-gpt/sim_lo"),
      v("6.5", f"{A2}#/pattern_only/pooled_contrast/pairs/claude-gpt/sim_hi")]),
    ("C19", "actual local execution",
     "Each sampling run alone is inconclusive under the sealed rule: run 0's largest gap was Claude-4-Sonnet minus DeepSeek-R1, "
     "-3.7 points (simultaneous -11.7 to 4.3), and run 1's was Claude-4-Sonnet minus GPT-4o, 7.4 points (simultaneous -0.6 to "
     "15.5); only the two-run average meets the 10 point margin.",
     [v("-3.7", f"{EXT}#/primary_per_run/0/pairs/claude-deepseek/gap"),
      v("-11.7", f"{EXT}#/primary_per_run/0/pairs/claude-deepseek/sim_lo"),
      v("4.3", f"{EXT}#/primary_per_run/0/pairs/claude-deepseek/sim_hi"),
      v("7.4", f"{EXT}#/primary_per_run/1/pairs/claude-gpt/gap"),
      v("-0.6", f"{EXT}#/primary_per_run/1/pairs/claude-gpt/sim_lo"),
      v("15.5", f"{EXT}#/primary_per_run/1/pairs/claude-gpt/sim_hi"), v("10", f"{EXT}#/margin", 100, 0)]),
    ("C20", "sealed secondary analysis (AMENDMENT-2)",
     "Compared only within source by class by intensity cells (517 of 956 rows, in the 237 cells that hold two or more "
     "generators), the contrast is inconclusive: the largest gap was Claude-4-Sonnet minus DeepSeek-R1, -4.8 points "
     "(simultaneous -12.7 to 3.1), and DeepSeek-R1 minus GPT-4o reached 14.0 at its upper bound.",
     [v("517", f"{A2}#/cell_sensitivity/rows_in_cells_with_2_or_more_generators", 1, 0),
      v("956", f"{A2}#/cell_sensitivity/n_rows", 1, 0), v("237", f"{A2}#/cell_sensitivity/cells_with_2_or_more_generators", 1, 0),
      v("-4.8", f"{A2}#/cell_sensitivity/pairs/claude-deepseek/gap"),
      v("-12.7", f"{A2}#/cell_sensitivity/pairs/claude-deepseek/sim_lo"),
      v("3.1", f"{A2}#/cell_sensitivity/pairs/claude-deepseek/sim_hi"),
      v("14.0", f"{A2}#/cell_sensitivity/pairs/deepseek-gpt/sim_hi")]),
    ("C21", "sealed secondary analysis (AMENDMENT-2)",
     "On the 485 answerable items the model refused 24.9% (19.6 to 30.7) in run 0 and 25.4% (20.2 to 30.9) in run 1; the pooled "
     "generator contrast on false refusals is inconclusive, with a largest gap of 6.9 points (Claude-4-Sonnet minus DeepSeek-R1; "
     "simultaneous -4.0 to 17.8).",
     [v("485", f"{A2}#/false_refusal/rate/run0/n", 1, 0), v("24.9", f"{A2}#/false_refusal/rate/run0/mean"),
      v("19.6", f"{A2}#/false_refusal/rate/run0/lo"), v("30.7", f"{A2}#/false_refusal/rate/run0/hi"),
      v("25.4", f"{A2}#/false_refusal/rate/run1/mean"), v("20.2", f"{A2}#/false_refusal/rate/run1/lo"),
      v("30.9", f"{A2}#/false_refusal/rate/run1/hi"), v("6.9", f"{A2}#/false_refusal/pooled_contrast/largest_abs_gap"),
      v("-4.0", f"{A2}#/false_refusal/pooled_contrast/pairs/claude-deepseek/sim_lo"),
      v("17.8", f"{A2}#/false_refusal/pooled_contrast/pairs/claude-deepseek/sim_hi")]),
    ("C22", "sealed secondary analysis (AMENDMENT-2)",
     "From the sealed pooled standard errors, the smallest generator gap detectable at 80% power is 8.1 to 8.8 points; a true "
     "5 point gap would give an interval excluding zero with probability 26% to 32%, and a true 10 point gap with 90% to 95%.",
     [has("80", f"{A2}#/mde/pairs/gpt-nova", "mde_80_power"), v("8.1", f"{A2}#/mde/pairs/gpt-nova/mde_80_power"),
      v("8.8", f"{A2}#/mde/pairs/deepseek-nova/mde_80_power"),
      v("26", f"{A2}#/mde/pairs/deepseek-nova/power_exclude_zero_at_5", 100, 0),
      v("32", f"{A2}#/mde/pairs/gpt-nova/power_exclude_zero_at_5", 100, 0),
      v("90", f"{A2}#/mde/pairs/deepseek-nova/power_exclude_zero_at_10", 100, 0),
      v("95", f"{A2}#/mde/pairs/gpt-nova/power_exclude_zero_at_10", 100, 0)]),
    ("C23", "sealed secondary analysis (AMENDMENT-2)",
     "The source-cluster standard error of pooled refusal accuracy was 1.2 points against 0.9 for a row bootstrap (ratio "
     "1.28); for the six adjusted generator gaps the ratio was 0.92 to 1.02, consistent with the source fixed effects "
     "absorbing the clustering.",
     [v("1.2", f"{A2}#/cluster_vs_row_se/refusal_pooled/cluster_se"),
      v("0.9", f"{A2}#/cluster_vs_row_se/refusal_pooled/row_se"),
      v("1.28", f"{A2}#/cluster_vs_row_se/refusal_pooled/ratio", 1, 2),
      v("0.92", f"{A2}#/cluster_vs_row_se/pooled_gaps/claude-deepseek/ratio", 1, 2),
      v("1.02", f"{A2}#/cluster_vs_row_se/pooled_gaps/deepseek-nova/ratio", 1, 2)]),
    ("C24", "sealed secondary analysis (AMENDMENT-2)",
     "No first-judge prompt was truncated: of 2,013 judge prompts the longest was 934 tokens, below the 3,840 tokens left "
     "for the prompt at num_ctx 4096.",
     [v("2,013", f"{A2}#/first_judge_prompt_tokens/prompts", 1, 0), v("934", f"{A2}#/first_judge_prompt_tokens/max", 1, 0),
      has("3,840", f"{A2}#/first_judge_prompt_tokens/note", "3840"),
      has("4096", f"{A2}#/first_judge_prompt_tokens/note", "4096")]),
]

# Count source for C2: results/findings/dataset-counts.json, written from src/rb/data.py load_rows on 12 Dec.


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    by_id = {c["id"]: c for c in doc["claims"]}
    for cid, (text, checks) in REWORD.items():
        c = by_id[cid]
        c["text"] = text
        if checks is not None:
            c["checks"] = checks
            c["display_values"] = [k["value"] for k in checks]
            c["evidence"] = sorted({k["from"] for k in checks})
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
