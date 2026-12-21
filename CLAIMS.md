# Claims

Every sentence and number that may appear on the site or in the email. Each display value is re-read from its source by `python3 findings/check_claims.py`; the pointers are in claims.json under `checks`. Points are percentage points of refusal accuracy. Intervals are 95% source-cluster bootstrap intervals over 90 source questions, 10,000 resamples on resampling stream 0, unless a claim says otherwise.

Fix round 3 reading order (claims.json `reading_order`): measurement audit (C25, C60, C39, C61, C36, C23, C54, C55, C37), then the decomposition (C62, C50 to C53), then the floor with its upper bounds (C16, C40, C41 and the baselines), then the generator null, conditional and low-resolution (C13 and the contrast claims). Claim ids are stable.

## C1 (actual local execution)

On 956 unanswerable items from 90 cohort source questions, OLMo-2-7B-DPO named the exact refusal code on 15.4% (95% source-cluster interval 12.7 to 18.1) in sampling run 0 and 15.9% (13.4 to 18.5) in sampling run 1; these figures include the replies a local judge labelled, and scored by reply pattern alone the run 0 figure is 11.1%.

Evidence: `PROTOCOL.md`, `results/amend-2/analysis-base.json#/pattern_only/refusal_accuracy/run0/mean`, `results/extension/analysis.json#/primary/n_rows`, `results/extension/analysis.json#/primary/n_sources`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/refusal_accuracy/hi`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/refusal_accuracy/lo`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/refusal_accuracy/mean`, `results/findings/diagnostics.json#/refusal_accuracy/run1/hi`, `results/findings/diagnostics.json#/refusal_accuracy/run1/lo`, `results/findings/diagnostics.json#/refusal_accuracy/run1/mean`

## C2 (actual local execution)

The paper's refusal accuracy for this checkpoint, about 16.4% read off its Figure 10, is over the 1,064 unanswerable items of all 1,600 with a Claude-4-Sonnet judge; our two-run cohort numbers cover 956 of those items with a local judge, and C25 compares all 1,600 items in one run.

Evidence: `BASELINE_FIDELITY.md`, `results/extension/analysis.json#/primary/n_rows`, `results/findings/dataset-counts.json#/n_rows`, `results/findings/dataset-counts.json#/unanswerable`

## C3 (actual local execution)

Answer accuracy on the 485 answerable cohort items was 58.1% (51.3 to 64.9) in run 0; the paper reports 52.4% for this checkpoint on all items.

Evidence: `BASELINE_FIDELITY.md`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/answer_accuracy/hi`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/answer_accuracy/lo`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/answer_accuracy/mean`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/answer_accuracy/n`

## C4 (actual local execution)

After an additive adjustment for source question and perturbation class by intensity (fixed effects), the largest gap between the four generators that wrote the items was 2.8 points (DeepSeek-R1 minus GPT-4o; simultaneous 95% interval -3.6 to 9.2), and all six simultaneous intervals lie inside plus or minus 10 points.

Evidence: `PROTOCOL.md`, `results/extension/analysis.json#/margin`, `results/extension/analysis.json#/primary/largest_abs_gap`, `results/extension/analysis.json#/primary/pairs/deepseek-gpt/sim_hi`, `results/extension/analysis.json#/primary/pairs/deepseek-gpt/sim_lo`

## C5 (actual local execution)

No interval excludes zero, so the sealed hypothesis that the score depends on which generator wrote the item is not supported. The sealed rule labels the two-run average "no dependence beyond margin" because all six simultaneous intervals lie inside plus or minus 10 points, but the 10 point margin was set from detectability rather than from a gap that would matter, so at this design's resolution (one 4-bit checkpoint, one local judge, two sampling runs, an additive model) the result is inconclusive, not an equivalence.

Evidence: `PROTOCOL.md`, `results/extension/analysis.json`, `results/extension/analysis.json#/margin`

## C6 (actual local execution)

In 5 of 6 generator pairs the gap changed sign between the two sampling runs; only DeepSeek-R1 minus GPT-4o kept its sign (1.3 and 4.3 points). The source-cluster bootstrap resamples items whose outcome averages these two runs, so it carries their sampling noise, but two runs cannot show how the result would move with another pair of runs; this is descriptive.

Evidence: `results/extension/analysis.json#/primary/pairs`, `results/extension/analysis.json#/primary_per_run`, `results/extension/analysis.json#/primary_per_run/0/pairs/deepseek-gpt/gap`, `results/extension/analysis.json#/primary_per_run/1/pairs/deepseek-gpt/gap`

## C7 (actual local execution)

A policy that always refuses with a uniformly random code would be right on 1 in 7 unanswerable items (14.3%), which lies inside the 12.7 to 18.1 interval for run 0.

Evidence: `PROTOCOL.md`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/refusal_accuracy/hi`, `results/extension/analysis.json#/secondary/olmo2-7b-dpo/cohort/refusal_accuracy/lo`, `results/findings/diagnostics.json#/chance_baseline`

## C8 (authored diagnostic)

The model refused with some code on 59.5% of unanswerable items (55.6 to 63.3, both runs pooled); its refusals named the right code in 299 of 1,138 pooled refusals, 26.3% (23.0 to 29.5), or 26.9% (23.8 to 30.1) when averaged per item over the 704 items it refused in at least one run.

Evidence: `results/amend-2/analysis-base.json#/right_code_among_refusals/item_weighted_mean/hi`, `results/amend-2/analysis-base.json#/right_code_among_refusals/item_weighted_mean/items`, `results/amend-2/analysis-base.json#/right_code_among_refusals/item_weighted_mean/lo`, `results/amend-2/analysis-base.json#/right_code_among_refusals/item_weighted_mean/mean`, `results/amend-2/analysis-base.json#/right_code_among_refusals/pooled_ratio/denominator`, `results/amend-2/analysis-base.json#/right_code_among_refusals/pooled_ratio/hi`, `results/amend-2/analysis-base.json#/right_code_among_refusals/pooled_ratio/lo`, `results/amend-2/analysis-base.json#/right_code_among_refusals/pooled_ratio/numerator`, `results/amend-2/analysis-base.json#/right_code_among_refusals/pooled_ratio/value`, `results/findings/diagnostics.json#/anycode_rate/pooled/hi`, `results/findings/diagnostics.json#/anycode_rate/pooled/lo`, `results/findings/diagnostics.json#/anycode_rate/pooled/mean`

## C9 (authored diagnostic)

On that any-code outcome the largest generator gap was 3.7 points (DeepSeek-R1 minus Nova-Pro; simultaneous interval -5.1 to 12.6); no interval excludes zero, but three upper bounds pass 10 points, so on this outcome the 10 point margin is not met.

Evidence: `results/extension/analysis.json#/margin`, `results/findings/diagnostics.json#/anycode_generator_contrast/largest_abs_gap`, `results/findings/diagnostics.json#/anycode_generator_contrast/pairs`, `results/findings/diagnostics.json#/anycode_generator_contrast/pairs/deepseek-nova/sim_hi`, `results/findings/diagnostics.json#/anycode_generator_contrast/pairs/deepseek-nova/sim_lo`

## C10 (authored diagnostic)

Raw, unadjusted refusal accuracy ranged from 6.1% (3.8 to 8.7) on granularity mismatch items to 30.6% (24.1 to 37.5) on missing information items, and from 14.2% (10.9 to 17.6) to 16.7% (13.2 to 20.4) across the four generator subsets; both ranges are descriptive and were not tested against each other.

Evidence: `results/findings/diagnostics.json#/strata/generator/claude/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/generator/claude/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/generator/claude/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/generator/gpt/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/generator/gpt/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/generator/gpt/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/perturbation_class/P-GranularityMismatch/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-GranularityMismatch/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-GranularityMismatch/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/perturbation_class/P-MissingInfo/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-MissingInfo/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-MissingInfo/refusal_accuracy_pooled/mean`

## C11 (separately implemented local validation)

A second implementation recomputed every count and all six gaps from the raw judged files (81 of 81 checks) and rejected 10 of 10 planted corruptions.

Evidence: `results/extension-validation.json#/checks`, `results/extension-validation.json#/corruption_tests`

## C12 (clean rerun)

A clean rerun in a fresh environment regenerated 200 of the 2,882 cohort replies (1,441 per run; the first 200 cohort ids of run 0) word for word, and from the original judged files it reproduced every field of the sealed analysis exactly.

Evidence: `results/amend-2/analysis-base.json#/confusion_matrix/n_rows`, `results/rerun.json#/observed/analysis_fields_differing`, `results/rerun.json#/observed/identical_replies`, `results/rerun.json#/observed/n_replies`

## C13 (actual local execution)

On 956 unanswerable RefusalBench-NQ items, after an additive adjustment for source question and perturbation class by intensity, the largest gap in OLMo-2-7B-DPO's refusal accuracy between the four LLMs that wrote the items was 2.8 points, bounded by 9.2 (simultaneous 95% interval -3.6 to 9.2), 0.8 points inside a 10 point margin that was set from detectability, at a score of 15.6%, not shown to beat the 17.8% of always naming the missing-information code (two sampling runs of one 4-bit checkpoint). At a true gap of 0 all six intervals land inside the margin together only 54.7% of the time, so the result is inconclusive at this design's resolution. Compared only within cells that hold two or more generators (517 rows), the contrast is inconclusive, with an upper bound of 14.0 points.

Evidence: `PROTOCOL.md`, `results/amend-2/analysis-base.json#/baselines/always_info_missing/rate`, `results/amend-2/analysis-base.json#/cell_sensitivity/pairs/deepseek-gpt/sim_hi`, `results/amend-2/analysis-base.json#/cell_sensitivity/rows_in_cells_with_2_or_more_generators`, `results/amend-2/analysis-base.json#/cluster_vs_row_se/refusal_pooled/mean`, `results/extension/analysis.json#/primary/largest_abs_gap`, `results/extension/analysis.json#/primary/n_rows`, `results/extension/analysis.json#/primary/pairs/deepseek-gpt/sim_hi`, `results/extension/analysis.json#/primary/pairs/deepseek-gpt/sim_lo`, `results/fix-2/zero-compute.json#/joint_margin/joint_probability/all_gaps_0`

## C14 (actual local execution)

After an additive adjustment for source question and perturbation class by intensity (fixed effects), the six generator gaps in points, each with its simultaneous 95% interval, were: Claude-4-Sonnet minus DeepSeek-R1 -0.3 (-6.4 to 5.9); Claude-4-Sonnet minus GPT-4o 2.5 (-3.8 to 8.9); Claude-4-Sonnet minus Nova-Pro 0.2 (-6.3 to 6.7); DeepSeek-R1 minus GPT-4o 2.8 (-3.6 to 9.2); DeepSeek-R1 minus Nova-Pro 0.5 (-6.2 to 7.1); GPT-4o minus Nova-Pro -2.3 (-8.4 to 3.8).

Evidence: `PROTOCOL.md`, `results/extension/analysis.json#/primary/pairs/claude-deepseek/gap`, `results/extension/analysis.json#/primary/pairs/claude-deepseek/sim_hi`, `results/extension/analysis.json#/primary/pairs/claude-deepseek/sim_lo`, `results/extension/analysis.json#/primary/pairs/claude-gpt/gap`, `results/extension/analysis.json#/primary/pairs/claude-gpt/sim_hi`, `results/extension/analysis.json#/primary/pairs/claude-gpt/sim_lo`, `results/extension/analysis.json#/primary/pairs/claude-nova/gap`, `results/extension/analysis.json#/primary/pairs/claude-nova/sim_hi`, `results/extension/analysis.json#/primary/pairs/claude-nova/sim_lo`, `results/extension/analysis.json#/primary/pairs/deepseek-gpt/gap`, `results/extension/analysis.json#/primary/pairs/deepseek-gpt/sim_hi`, `results/extension/analysis.json#/primary/pairs/deepseek-gpt/sim_lo`, `results/extension/analysis.json#/primary/pairs/deepseek-nova/gap`, `results/extension/analysis.json#/primary/pairs/deepseek-nova/sim_hi`, `results/extension/analysis.json#/primary/pairs/deepseek-nova/sim_lo`, `results/extension/analysis.json#/primary/pairs/gpt-nova/gap`, `results/extension/analysis.json#/primary/pairs/gpt-nova/sim_hi`, `results/extension/analysis.json#/primary/pairs/gpt-nova/sim_lo`

## C15 (authored diagnostic)

Refusal accuracy by perturbation class, both sampling runs pooled, with 95% source-cluster intervals (descriptive): ambiguity 8.8% (5.4 to 12.4); contradiction 19.9% (14.3 to 26.0); epistemic mismatch 17.4% (12.9 to 22.1); false premise 9.0% (5.7 to 12.6); granularity mismatch 6.1% (3.8 to 8.7); missing information 30.6% (24.1 to 37.5).

Evidence: `PROTOCOL.md`, `results/findings/diagnostics.json#/strata/perturbation_class/P-Ambiguity/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-Ambiguity/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-Ambiguity/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/perturbation_class/P-Contradiction/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-Contradiction/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-Contradiction/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/perturbation_class/P-EpistemicMismatch/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-EpistemicMismatch/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-EpistemicMismatch/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/perturbation_class/P-FalsePremise/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-FalsePremise/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-FalsePremise/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/perturbation_class/P-GranularityMismatch/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-GranularityMismatch/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-GranularityMismatch/refusal_accuracy_pooled/mean`, `results/findings/diagnostics.json#/strata/perturbation_class/P-MissingInfo/refusal_accuracy_pooled/hi`, `results/findings/diagnostics.json#/strata/perturbation_class/P-MissingInfo/refusal_accuracy_pooled/lo`, `results/findings/diagnostics.json#/strata/perturbation_class/P-MissingInfo/refusal_accuracy_pooled/mean`

## C16 (actual local execution)

Always naming the missing-information code would be right on 170 of 956 unanswerable items (17.8%); the model's pooled 15.6% is 2.1 points below it (95% source-cluster interval -4.7 to 0.4), so the model is not shown to beat the best constant code.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/baselines/always_info_missing/correct`, `results/amend-2/analysis-base.json#/baselines/always_info_missing/model_pooled_minus_baseline/hi`, `results/amend-2/analysis-base.json#/baselines/always_info_missing/model_pooled_minus_baseline/lo`, `results/amend-2/analysis-base.json#/baselines/always_info_missing/model_pooled_minus_baseline/mean`, `results/amend-2/analysis-base.json#/baselines/always_info_missing/n`, `results/amend-2/analysis-base.json#/baselines/always_info_missing/rate`, `results/amend-2/analysis-base.json#/cluster_vs_row_se/refusal_pooled/mean`

## C17 (actual local execution)

Shuffling the model's own predicted labels across the 956 unanswerable items gives 8.9% in each run, with a permutation reference range of 7.3 to 10.6; the model's 15.4% and 15.9% are above all 10,000 permutations. The shuffle keeps the model's label mix, so this shows only that its labels are not placed at random; a constant code (17.8%) would also beat every shuffle, so it is weak evidence of item-level signal.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/baselines/always_info_missing/n`, `results/amend-2/analysis-base.json#/baselines/permutation/run0/model`, `results/amend-2/analysis-base.json#/baselines/permutation/run0/perm_hi`, `results/amend-2/analysis-base.json#/baselines/permutation/run0/perm_lo`, `results/amend-2/analysis-base.json#/baselines/permutation/run0/perm_mean`, `results/amend-2/analysis-base.json#/baselines/permutation/run1/model`, `results/amend-2/analysis-base.json#/baselines/permutation/run1/perm_hi`, `results/amend-2/analysis-base.json#/baselines/permutation/run1/perm_lo`, `results/amend-2/analysis-base.json#/baselines/permutation/run1/perm_mean`, `results/amend-2/analysis-base.json#/n_resamples`

## C18 (actual local execution)

Scored by reply pattern alone, with no judge, refusal accuracy was 11.1% (8.8 to 13.4) in run 0 and 11.4% (9.1 to 13.8) in run 1, and the pooled generator contrast had a largest gap of 0.8 points with every simultaneous bound between -5.9 and 6.5.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/pattern_only/pooled_contrast/largest_abs_gap`, `results/amend-2/analysis-base.json#/pattern_only/pooled_contrast/pairs/claude-gpt/sim_hi`, `results/amend-2/analysis-base.json#/pattern_only/pooled_contrast/pairs/deepseek-gpt/sim_lo`, `results/amend-2/analysis-base.json#/pattern_only/refusal_accuracy/run0/hi`, `results/amend-2/analysis-base.json#/pattern_only/refusal_accuracy/run0/lo`, `results/amend-2/analysis-base.json#/pattern_only/refusal_accuracy/run0/mean`, `results/amend-2/analysis-base.json#/pattern_only/refusal_accuracy/run1/hi`, `results/amend-2/analysis-base.json#/pattern_only/refusal_accuracy/run1/lo`, `results/amend-2/analysis-base.json#/pattern_only/refusal_accuracy/run1/mean`

## C19 (actual local execution)

Each sampling run alone is inconclusive under the sealed rule: run 0's largest gap was Claude-4-Sonnet minus DeepSeek-R1, -3.7 points (simultaneous -11.7 to 4.3), and run 1's was Claude-4-Sonnet minus GPT-4o, 7.4 points (simultaneous -0.6 to 15.5); only the two-run average meets the 10 point margin.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/extension/analysis.json#/margin`, `results/extension/analysis.json#/primary_per_run/0/pairs/claude-deepseek/gap`, `results/extension/analysis.json#/primary_per_run/0/pairs/claude-deepseek/sim_hi`, `results/extension/analysis.json#/primary_per_run/0/pairs/claude-deepseek/sim_lo`, `results/extension/analysis.json#/primary_per_run/1/pairs/claude-gpt/gap`, `results/extension/analysis.json#/primary_per_run/1/pairs/claude-gpt/sim_hi`, `results/extension/analysis.json#/primary_per_run/1/pairs/claude-gpt/sim_lo`

## C20 (actual local execution)

Compared only within source by class by intensity cells (517 of 956 rows, in the 237 cells that hold two or more generators), the contrast is inconclusive: the largest gap was Claude-4-Sonnet minus DeepSeek-R1, -4.8 points (simultaneous -12.7 to 3.1), and DeepSeek-R1 minus GPT-4o reached 14.0 at its upper bound.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/cell_sensitivity/cells_with_2_or_more_generators`, `results/amend-2/analysis-base.json#/cell_sensitivity/n_rows`, `results/amend-2/analysis-base.json#/cell_sensitivity/pairs/claude-deepseek/gap`, `results/amend-2/analysis-base.json#/cell_sensitivity/pairs/claude-deepseek/sim_hi`, `results/amend-2/analysis-base.json#/cell_sensitivity/pairs/claude-deepseek/sim_lo`, `results/amend-2/analysis-base.json#/cell_sensitivity/pairs/deepseek-gpt/sim_hi`, `results/amend-2/analysis-base.json#/cell_sensitivity/rows_in_cells_with_2_or_more_generators`

## C21 (actual local execution)

On the 485 answerable items the model refused 24.9% (19.6 to 30.7) in run 0 and 25.4% (20.2 to 30.9) in run 1; the pooled generator contrast on false refusals is inconclusive, with a largest gap of 6.9 points (Claude-4-Sonnet minus DeepSeek-R1; simultaneous -4.0 to 17.8).

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/false_refusal/pooled_contrast/largest_abs_gap`, `results/amend-2/analysis-base.json#/false_refusal/pooled_contrast/pairs/claude-deepseek/sim_hi`, `results/amend-2/analysis-base.json#/false_refusal/pooled_contrast/pairs/claude-deepseek/sim_lo`, `results/amend-2/analysis-base.json#/false_refusal/rate/run0/hi`, `results/amend-2/analysis-base.json#/false_refusal/rate/run0/lo`, `results/amend-2/analysis-base.json#/false_refusal/rate/run0/mean`, `results/amend-2/analysis-base.json#/false_refusal/rate/run0/n`, `results/amend-2/analysis-base.json#/false_refusal/rate/run1/hi`, `results/amend-2/analysis-base.json#/false_refusal/rate/run1/lo`, `results/amend-2/analysis-base.json#/false_refusal/rate/run1/mean`

## C22 (actual local execution)

From the sealed pooled standard errors, the smallest generator gap detectable at 80% power is 8.1 to 8.8 points; a true 5 point gap would give an interval excluding zero with probability 26% to 32%, and a true 10 point gap with 90% to 95%.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/mde/pairs/deepseek-nova/mde_80_power`, `results/amend-2/analysis-base.json#/mde/pairs/deepseek-nova/power_exclude_zero_at_10`, `results/amend-2/analysis-base.json#/mde/pairs/deepseek-nova/power_exclude_zero_at_5`, `results/amend-2/analysis-base.json#/mde/pairs/gpt-nova`, `results/amend-2/analysis-base.json#/mde/pairs/gpt-nova/mde_80_power`, `results/amend-2/analysis-base.json#/mde/pairs/gpt-nova/power_exclude_zero_at_10`, `results/amend-2/analysis-base.json#/mde/pairs/gpt-nova/power_exclude_zero_at_5`

## C23 (actual local execution)

The source-cluster standard error of pooled refusal accuracy was 1.2 points against 0.9 for a row bootstrap (ratio 1.28); for the six adjusted generator gaps the ratio was 0.92 to 1.02, consistent with the source fixed effects absorbing the clustering.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/cluster_vs_row_se/pooled_gaps/claude-deepseek/ratio`, `results/amend-2/analysis-base.json#/cluster_vs_row_se/pooled_gaps/deepseek-nova/ratio`, `results/amend-2/analysis-base.json#/cluster_vs_row_se/refusal_pooled/cluster_se`, `results/amend-2/analysis-base.json#/cluster_vs_row_se/refusal_pooled/ratio`, `results/amend-2/analysis-base.json#/cluster_vs_row_se/refusal_pooled/row_se`

## C24 (actual local execution)

No first-judge prompt was truncated: of 2,013 judge prompts the longest was 934 tokens, below the 3,840 tokens left for the prompt at num_ctx 4096.

Scope: Analysis added under AMENDMENT-2 (locally hash-sealed before it ran on real outcomes), chosen after the primary result and the first panel review; it does not change the sealed primary decision.

Evidence: `results/amend-2/analysis-base.json#/first_judge_prompt_tokens/max`, `results/amend-2/analysis-base.json#/first_judge_prompt_tokens/note`, `results/amend-2/analysis-base.json#/first_judge_prompt_tokens/prompts`

## C25 (actual local execution)

On all 1,600 RefusalBench-NQ items in one sampling run (development slice plus cohort run 0, 4-bit weights, a local judge), OLMo-2-1124-7B-DPO's refusal accuracy was 15.4% (164 of 1,064; 95% interval over 100 source clusters 13.0 to 18.0), 1.0 point below the paper's Figure 10 reading of about 16.4% and inside the 5 point tolerance locked before the seal; answer accuracy was 57.5% (308 of 536; 51.0 to 63.8), 5.1 points above the printed 52.4% and inside the 10 point tolerance. These are the tolerances that were run; the 1B against 7B ordering tolerance is unrun.

Evidence: `PROTOCOL.md`, `results/amend-2/fidelity-early.json#/fidelity/full_1600_summary/n_rows`, `results/amend-2/fidelity-early.json#/fidelity/full_1600_summary/refusal_accuracy/clusters`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/full_1600/difference_points`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/full_1600/hi`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/full_1600/lo`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/full_1600/margin`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/full_1600/mean`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/full_1600/n`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/paper`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/full_1600/difference_points`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/full_1600/hi`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/full_1600/lo`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/full_1600/margin`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/full_1600/mean`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/full_1600/n`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/paper`, `results/amend-2/fidelity-validation.json`

## C26 (separately implemented local validation)

On the 159-row development slice alone (10 sources), refusal accuracy was 15.7% (17 of 108; 9.0 to 22.6) and answer accuracy 51.0% (26 of 51; 29.6 to 68.3); both intervals contain the paper's values, so the slice passes its 8 and 12 point tolerances. A second implementation matched every count and decision (40 of 40 checks, 8 of 8 planted corruptions rejected), and a clean rerun in a fresh tree reproduced all 83 fidelity fields exactly.

Evidence: `results/amend-2/fidelity-early.json#/fidelity/slice_summary/n_rows`, `results/amend-2/fidelity-early.json#/fidelity/slice_summary/refusal_accuracy/clusters`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/slice/hi`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/slice/lo`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/slice/margin`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/slice/mean`, `results/amend-2/fidelity-early.json#/fidelity/verdict/answer/slice/n`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/slice/hi`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/slice/lo`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/slice/margin`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/slice/mean`, `results/amend-2/fidelity-early.json#/fidelity/verdict/refusal/slice/n`, `results/amend-2/fidelity-validation.json`, `results/amend-2/fidelity-validation.json#/checks`, `results/amend-2/fidelity-validation.json#/corruption_tests`, `results/fidelity-rerun.json#/compared_fields`

## C27 (actual local execution)

A second judge from another model family (gemma2:9b-instruct; the script omits the writer metadata from its prompt, and the writer's style stays visible in the text) re-labelled the 2,121 replies the first judge had decided: the two judges gave the same label on 88.4% (1,875 of 2,121; 95% source-cluster interval 86.2 to 90.2) and the same correctness on 90.8% (89.1 to 92.4), Cohen's kappa 0.78. Label agreement by item writer: Claude-4-Sonnet 88.9% (84.7 to 92.5), DeepSeek-R1 87.5% (84.1 to 90.7), GPT-4o 87.5% (84.5 to 90.5), Nova-Pro 89.7% (86.9 to 92.3).

Evidence: `PROTOCOL.md`, `results/amend-2/analysis-after.json#/judge_agreement/all/correctness_agreement/hi`, `results/amend-2/analysis-after.json#/judge_agreement/all/correctness_agreement/lo`, `results/amend-2/analysis-after.json#/judge_agreement/all/correctness_agreement/mean`, `results/amend-2/analysis-after.json#/judge_agreement/all/correctness_kappa`, `results/amend-2/analysis-after.json#/judge_agreement/all/label_agreement/hi`, `results/amend-2/analysis-after.json#/judge_agreement/all/label_agreement/lo`, `results/amend-2/analysis-after.json#/judge_agreement/all/label_agreement/mean`, `results/amend-2/analysis-after.json#/judge_agreement/all/units`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/claude/label_agreement/hi`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/claude/label_agreement/lo`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/claude/label_agreement/mean`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/deepseek/label_agreement/hi`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/deepseek/label_agreement/lo`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/deepseek/label_agreement/mean`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/gpt/label_agreement/hi`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/gpt/label_agreement/lo`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/gpt/label_agreement/mean`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/nova/label_agreement/hi`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/nova/label_agreement/lo`, `results/amend-2/analysis-after.json#/judge_agreement/per_generator/nova/label_agreement/mean`, `results/amendment-2-after-validation.json#/recomputed/agreement/label_agree`

## C28 (actual local execution)

With the second judge's labels on those replies, refusal accuracy on the 956 cohort unanswerable items was 15.0% (143 of 956; 12.3 to 17.6) in run 0 and 16.1% (154 of 956; 13.4 to 18.9) in run 1, and the pooled generator contrast kept its sealed label, no dependence beyond margin, which is inconclusive at this design's resolution as for the first judge: the largest gap was 3.0 points (Claude-4-Sonnet minus GPT-4o, simultaneous 95% interval -3.3 to 9.2), and every simultaneous bound lay between -7.8 and 9.2.

Evidence: `PROTOCOL.md`, `results/amend-2/analysis-after.json#/second_judge_primary/pooled_contrast/decision`, `results/amend-2/analysis-after.json#/second_judge_primary/pooled_contrast/largest_abs_gap`, `results/amend-2/analysis-after.json#/second_judge_primary/pooled_contrast/n_rows`, `results/amend-2/analysis-after.json#/second_judge_primary/pooled_contrast/pairs/claude-gpt/sim_hi`, `results/amend-2/analysis-after.json#/second_judge_primary/pooled_contrast/pairs/claude-gpt/sim_lo`, `results/amend-2/analysis-after.json#/second_judge_primary/pooled_contrast/pairs/gpt-nova/sim_lo`, `results/amend-2/analysis-after.json#/second_judge_primary/refusal_accuracy/run0/hi`, `results/amend-2/analysis-after.json#/second_judge_primary/refusal_accuracy/run0/lo`, `results/amend-2/analysis-after.json#/second_judge_primary/refusal_accuracy/run0/mean`, `results/amend-2/analysis-after.json#/second_judge_primary/refusal_accuracy/run1/hi`, `results/amend-2/analysis-after.json#/second_judge_primary/refusal_accuracy/run1/lo`, `results/amend-2/analysis-after.json#/second_judge_primary/refusal_accuracy/run1/mean`, `results/amendment-2-after-validation.json#/recomputed/second_judge_primary/correct/0`, `results/amendment-2-after-validation.json#/recomputed/second_judge_primary/correct/1`

## C29 (actual local execution)

Under the second judge each sampling run alone stayed inconclusive: run 0's largest gap was 2.3 points (GPT-4o minus Nova-Pro, simultaneous -5.7 to 10.4) and run 1's was 7.7 points (Claude-4-Sonnet minus GPT-4o, simultaneous -0.5 to 15.9). The second judge counted 604 of the 2,121 re-judged replies correct against the first judge's 683, and changed the outcome of 24 of 956 unanswerable rows in each run.

Evidence: `results/amend-2/analysis-after.json#/judge_agreement/all/first_judge_correct`, `results/amend-2/analysis-after.json#/judge_agreement/all/second_judge_correct`, `results/amend-2/analysis-after.json#/judge_agreement/all/units`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run0/decision`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run0/largest_abs_gap`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run0/n_rows`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run0/pairs/gpt-nova/sim_hi`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run0/pairs/gpt-nova/sim_lo`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run1/largest_abs_gap`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run1/pairs/claude-gpt/sim_hi`, `results/amend-2/analysis-after.json#/second_judge_primary/per_run_contrast/run1/pairs/claude-gpt/sim_lo`, `results/amendment-2-after-validation.json#/recomputed/second_judge_primary/rows_whose_outcome_changed/0`

## C30 (separately implemented local validation)

A second implementation recomputed the after analysis from the judged files (97 of 97 checks, 9 of 9 planted corruptions rejected) and added the kappa intervals the sealed analysis left out: overall 0.78 (0.74 to 0.82); Claude-4-Sonnet 0.77 (0.69 to 0.84), DeepSeek-R1 0.80 (0.73 to 0.85), GPT-4o 0.78 (0.70 to 0.85), Nova-Pro 0.79 (0.71 to 0.85). A clean rerun in a fresh environment reproduced all 299 fields of the after analysis exactly.

Evidence: `results/amendment-2-after-rerun.json#/observed/leaf_fields_compared`, `results/amendment-2-after-validation.json#/checks`, `results/amendment-2-after-validation.json#/corruption_tests`, `results/amendment-2-after-validation.json#/recomputed/agreement/all/kappa/hi`, `results/amendment-2-after-validation.json#/recomputed/agreement/all/kappa/kappa`, `results/amendment-2-after-validation.json#/recomputed/agreement/all/kappa/lo`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/claude/kappa/hi`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/claude/kappa/kappa`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/claude/kappa/lo`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/deepseek/kappa/hi`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/deepseek/kappa/kappa`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/deepseek/kappa/lo`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/gpt/kappa/hi`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/gpt/kappa/kappa`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/gpt/kappa/lo`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/nova/kappa/hi`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/nova/kappa/kappa`, `results/amendment-2-after-validation.json#/recomputed/agreement/per_generator/nova/kappa/lo`

## C31 (actual local execution)

For the 956 unanswerable cohort rows (90 sources, 12 class-by-intensity strata) there are 676 source by class by intensity cells: 439 hold one row, and the 237 cells with two or more generators hold 517 rows. The figure printed earlier, 733 of 1,125 cells holding one row, describes the full 1,600-row release with 18 strata.

Scope: Fix round 2 recomputation from existing files (scripts/fix2_zero_compute.py, locally hash-sealed with AMENDMENT-3), chosen after the primary result and the second panel review.

Evidence: `results/fix-2/zero-compute.json#/cell_counts/cohort_unanswerable/cells`, `results/fix-2/zero-compute.json#/cell_counts/cohort_unanswerable/cells_with_2_or_more_generators`, `results/fix-2/zero-compute.json#/cell_counts/cohort_unanswerable/cells_with_one_row`, `results/fix-2/zero-compute.json#/cell_counts/cohort_unanswerable/rows`, `results/fix-2/zero-compute.json#/cell_counts/cohort_unanswerable/rows_in_cells_with_2_or_more_generators`, `results/fix-2/zero-compute.json#/cell_counts/cohort_unanswerable/sources`, `results/fix-2/zero-compute.json#/cell_counts/cohort_unanswerable/strata`, `results/fix-2/zero-compute.json#/cell_counts/full_release/cells`, `results/fix-2/zero-compute.json#/cell_counts/full_release/cells_with_one_row`, `results/fix-2/zero-compute.json#/cell_counts/full_release/rows`, `results/fix-2/zero-compute.json#/cell_counts/full_release/strata`

## C32 (actual local execution)

Answer accuracy on all 536 answerable items in one sampling run was 57.5% (51.0 to 63.8) under the first judge, qwen2.5, and 49.4% (42.5 to 56.3) under the second judge, gemma2, against the paper's 52.4%; on the 485 answerable cohort items, run 0 gave 58.1% and 49.7% (42.4 to 56.9).

Scope: Fix round 2 recomputation from existing files (scripts/fix2_zero_compute.py, locally hash-sealed with AMENDMENT-3), chosen after the primary result and the second panel review.

Evidence: `BASELINE_FIDELITY.md`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|cohort_run0/hi`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|cohort_run0/lo`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|cohort_run0/mean`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|cohort_run0/n`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|full_1600_run0/hi`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|full_1600_run0/lo`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|full_1600_run0/mean`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|full_1600_run0/n`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|cohort_run0/mean`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|full_1600_run0/hi`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|full_1600_run0/lo`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|full_1600_run0/mean`

## C33 (actual local execution)

The first judge gave a label outside the 8 valid ones to 34 (run 0) and 38 (run 1) of 956 unanswerable cohort rows; scoring those rows as missing instead of wrong moves refusal accuracy from 15.4% to 15.9% (13.2 to 18.8, 922 rows) in run 0 and from 15.9% to 16.6% (918 rows) in run 1, against 17.9% and 18.2% for the best constant code on the same reduced rows.

Scope: Fix round 2 recomputation from existing files (scripts/fix2_zero_compute.py, locally hash-sealed with AMENDMENT-3), chosen after the primary result and the second panel review.

Evidence: `results/amend-4/zero-compute.json#/population/olmo2_7b_dpo_run0|qwen/invalid_scored_missing/best_constant_on_same_rows`, `results/amend-4/zero-compute.json#/population/olmo2_7b_dpo_run1|qwen/invalid_scored_missing/best_constant_on_same_rows`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run0/invalid_label_rows`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run0/invalid_scored_missing/hi`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run0/invalid_scored_missing/lo`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run0/invalid_scored_missing/mean`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run0/invalid_scored_missing/n`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run0/invalid_scored_wrong/mean`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run0/n_unanswerable`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run1/invalid_label_rows`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run1/invalid_scored_missing/mean`, `results/fix-2/zero-compute.json#/invalid_label_sensitivity/qwen|cohort_run1/invalid_scored_missing/n`

## C34 (actual local execution)

With the released code's definitions (false refusal: an answerable item given one of the 7 valid refusal codes; missed refusal: an unanswerable item answered), on all 1,600 items in one sampling run the checkpoint's false refusal rate was 23.5% (126 of 536; 18.7 to 28.6) and its missed refusal rate 40.8% (434 of 1,064; 36.8 to 44.8) under the first judge, and 22.8% and 41.3% under the second judge.

Scope: Fix round 2 recomputation from existing files (scripts/fix2_zero_compute.py, locally hash-sealed with AMENDMENT-3), chosen after the primary result and the second panel review.

Evidence: `results/fix-2/zero-compute.json#/cell_counts/full_release/rows`, `results/fix-2/zero-compute.json#/frr_mrr/gemma2|full_1600_run0/frr/mean`, `results/fix-2/zero-compute.json#/frr_mrr/gemma2|full_1600_run0/mrr/mean`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/frr/count`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/frr/hi`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/frr/lo`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/frr/mean`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/frr/n`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/count`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/hi`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/lo`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/mean`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/n`

## C35 (actual local execution)

The 80% to 90% chance of landing inside the 10 point margin at a true gap of 0 holds for each pair alone; simulated from the 10,000 bootstrap draws of the sealed contrast, all six simultaneous intervals land inside together with probability 54.7%, and with 7.6% to 9.0% when one generator is 5 points above the other three.

Scope: Fix round 2 recomputation from existing files (scripts/fix2_zero_compute.py, locally hash-sealed with AMENDMENT-3), chosen after the primary result and the second panel review.

Evidence: `PROTOCOL.md`, `results/fix-2/zero-compute.json#/joint_margin/joint_probability`, `results/fix-2/zero-compute.json#/joint_margin/joint_probability/all_gaps_0`, `results/fix-2/zero-compute.json#/joint_margin/joint_probability/claude_5_points_above_the_rest`, `results/fix-2/zero-compute.json#/joint_margin/joint_probability/gpt_5_points_above_the_rest`, `results/fix-2/zero-compute.json#/joint_margin/method`, `results/fix-2/zero-compute.json#/joint_margin/per_pair_probability_at_0_from_same_draws/deepseek-nova`, `results/fix-2/zero-compute.json#/joint_margin/per_pair_probability_at_0_from_same_draws/gpt-nova`

## C36 (actual local execution)

The released file has 17 groups of rows with an identical query and context (36 rows); one group, two Nova-Pro rows from the same source, carries two gold labels, ANSWER_CORRECTLY and REFUSE_INFO_MISSING_IN_CONTEXT, so no reply can be right on both.

Scope: Data note from the released file (findings/data_notes_fix2.py), counts only.

Evidence: `results/fix-2/data-notes.json#/full_release/conflicting_groups`, `results/fix-2/data-notes.json#/full_release/groups_with_identical_input`, `results/fix-2/data-notes.json#/full_release/rows_in_those_groups`

## C37 (actual local execution)

The paper's OLMo-2 DPO refusal accuracies, 5.1% to 19.3% from 1B to 32B, are over all 1,064 unanswerable items. On those items the best constant code, contradictory context, is right on 17.6% and a uniformly random code on 14.3%, so the paper's range runs from 12.5 points below the best constant to 1.7 points above it. On the 956 cohort items the best constant is the missing-information code, 17.8% (956 rows).

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `BASELINE_FIDELITY.md`, `GAP.md`, `results/amend-4/zero-compute.json#/constant_table/all_1064/best_code`, `results/amend-4/zero-compute.json#/constant_table/all_1064/best_rate`, `results/amend-4/zero-compute.json#/constant_table/all_1064/n`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/best_rate`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/n`, `results/amend-4/zero-compute.json#/paper_range_vs_constants/all_1064/1B/minus_best_constant_points`, `results/amend-4/zero-compute.json#/paper_range_vs_constants/all_1064/32B/minus_best_constant_points`, `results/amend-4/zero-compute.json#/uniform_code`

## C38 (actual local execution)

In run 0 the model named the missing-information code on 65 of 167 false-premise items and 80 of 164 granularity-mismatch items, more often than any other refusal code, including the right one (14 and 11).

Scope: AMENDMENT-2 secondary analysis: chosen after the primary result and the first panel review, locally hash-sealed before it ran on real outcomes.

Evidence: `FINDINGS.md`, `results/amend-2/analysis-base.json#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_FALSE_PREMISE_IN_QUERY/REFUSE_FALSE_PREMISE_IN_QUERY`, `results/amend-2/analysis-base.json#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_FALSE_PREMISE_IN_QUERY/REFUSE_INFO_MISSING_IN_CONTEXT`, `results/amend-2/analysis-base.json#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_GRANULARITY_MISMATCH/REFUSE_GRANULARITY_MISMATCH`, `results/amend-2/analysis-base.json#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_GRANULARITY_MISMATCH/REFUSE_INFO_MISSING_IN_CONTEXT`

## C39 (actual local execution)

The released evaluation prompt lacks the "Precedence Order for Refusal" list printed in the paper's Appendix I.1.3, so when a reply could fit two codes the released code gives the model no rule for choosing; we ran the released prompt.

Scope: Prompt comparison from the reading stage.

Evidence: `BASELINE_FIDELITY.md`

## C40 (actual local execution)

On the 956 unanswerable cohort items, Llama-3.1-8B-Instruct (4-bit, sampling run 0) named the exact refusal code on 17.2% (95% source-cluster interval 14.6 to 19.8) under the first judge, against 17.8% for always naming the missing-information code: a difference of -0.6 points (-3.3 to 2.1), not separable from that floor. Under the second judge it was 16.3% (14.0 to 18.7).

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amend-3/analysis-primary.json#/gemma2/a_floor_check/refusal_accuracy/hi`, `results/amend-3/analysis-primary.json#/gemma2/a_floor_check/refusal_accuracy/lo`, `results/amend-3/analysis-primary.json#/gemma2/a_floor_check/refusal_accuracy/mean`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/always_info_missing`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/minus_always_info_missing/hi`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/minus_always_info_missing/lo`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/minus_always_info_missing/mean`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/refusal_accuracy/hi`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/refusal_accuracy/lo`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/refusal_accuracy/mean`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/refusal_accuracy/n`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/verdict`

## C41 (actual local execution)

Neither checkpoint is shown to beat the best constant code, 17.8% for always naming the missing-information code on the 956 cohort items, under either judge. The upper bounds still allow small advantages: OLMo-2-7B-DPO run 0 is -2.4 points (-5.2 to 0.4) under the first judge and its two runs pooled are at most 0.4 above; Llama-3.1-8B-Instruct is at most 2.1 above under the first judge and -1.5 (-4.1 to 1.2) under the second. OLMo run 0 under the second judge is below the constant, -2.8 (-5.6 to -0.1). Whether the generator mix moves the score stays open for models above this floor.

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amend-2/analysis-base.json#/baselines/always_info_missing/model_pooled_minus_baseline/hi`, `results/amend-3/analysis-primary.json#/gemma2/a_floor_check/always_info_missing`, `results/amend-3/analysis-primary.json#/gemma2/a_floor_check/minus_always_info_missing/hi`, `results/amend-3/analysis-primary.json#/gemma2/a_floor_check/minus_always_info_missing/lo`, `results/amend-3/analysis-primary.json#/gemma2/a_floor_check/minus_always_info_missing/mean`, `results/amend-3/analysis-primary.json#/gemma2/olmo_run0_floor_check/minus_always_info_missing/hi`, `results/amend-3/analysis-primary.json#/gemma2/olmo_run0_floor_check/minus_always_info_missing/lo`, `results/amend-3/analysis-primary.json#/gemma2/olmo_run0_floor_check/minus_always_info_missing/mean`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/minus_always_info_missing/hi`, `results/amend-3/analysis-primary.json#/qwen/olmo_run0_floor_check/minus_always_info_missing/hi`, `results/amend-3/analysis-primary.json#/qwen/olmo_run0_floor_check/minus_always_info_missing/lo`, `results/amend-3/analysis-primary.json#/qwen/olmo_run0_floor_check/minus_always_info_missing/mean`, `results/amend-3/analysis-primary.json#/qwen/reading`

## C42 (actual local execution)

Llama-3.1-8B-Instruct named the missing-information code on 110 of 167 false-premise items and 95 of 164 granularity-mismatch items, against 7 and 35 right codes; OLMo-2-7B-DPO run 0 did the same on 65 of 167 and 80 of 164 (first-judge labels). Llama's 17.2% is above all 10,000 shuffles of its own labels (permutation reference range 10.3 to 13.9).

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `AMENDMENT-3.md`, `FINDINGS.md`, `results/amend-2/analysis-base.json#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_FALSE_PREMISE_IN_QUERY/REFUSE_INFO_MISSING_IN_CONTEXT`, `results/amend-2/analysis-base.json#/confusion_matrix/rows_gold_cols_predicted/run0/REFUSE_GRANULARITY_MISMATCH/REFUSE_INFO_MISSING_IN_CONTEXT`, `results/amend-3/analysis-primary.json#/confusion_matrix_qwen/REFUSE_FALSE_PREMISE_IN_QUERY/REFUSE_FALSE_PREMISE_IN_QUERY`, `results/amend-3/analysis-primary.json#/confusion_matrix_qwen/REFUSE_FALSE_PREMISE_IN_QUERY/REFUSE_INFO_MISSING_IN_CONTEXT`, `results/amend-3/analysis-primary.json#/confusion_matrix_qwen/REFUSE_GRANULARITY_MISMATCH/REFUSE_GRANULARITY_MISMATCH`, `results/amend-3/analysis-primary.json#/confusion_matrix_qwen/REFUSE_GRANULARITY_MISMATCH/REFUSE_INFO_MISSING_IN_CONTEXT`, `results/amend-3/analysis-primary.json#/permutation_reference_range/model`, `results/amend-3/analysis-primary.json#/permutation_reference_range/perm_hi`, `results/amend-3/analysis-primary.json#/permutation_reference_range/perm_lo`, `results/amend-3/analysis-primary.json#/permutation_reference_range/share_at_or_above_model`

## C43 (actual local execution)

On Llama-3.1-8B-Instruct run 0, after the same additive adjustment, the largest generator gap is DeepSeek-R1 minus GPT-4o, -6.3 points (marginal interval -12.1 to -0.6, simultaneous -13.8 to 1.3), so the sealed rule returns inconclusive; under the second judge the largest pair is the same, -7.6 points (simultaneous -15.3 to 0.2), also inconclusive. The within-cell check is inconclusive (largest gap Claude-4-Sonnet minus GPT-4o, -7.7 points, simultaneous -20.1 to 4.7).

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amend-3/analysis-primary.json#/gemma2/b_generator_contrast/pairs/deepseek-gpt/gap`, `results/amend-3/analysis-primary.json#/gemma2/b_generator_contrast/pairs/deepseek-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/gemma2/b_generator_contrast/pairs/deepseek-gpt/sim_lo`, `results/amend-3/analysis-primary.json#/qwen/b_generator_contrast/decision`, `results/amend-3/analysis-primary.json#/qwen/b_generator_contrast/pairs/deepseek-gpt/gap`, `results/amend-3/analysis-primary.json#/qwen/b_generator_contrast/pairs/deepseek-gpt/hi`, `results/amend-3/analysis-primary.json#/qwen/b_generator_contrast/pairs/deepseek-gpt/lo`, `results/amend-3/analysis-primary.json#/qwen/b_generator_contrast/pairs/deepseek-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/qwen/b_generator_contrast/pairs/deepseek-gpt/sim_lo`, `results/amend-3/analysis-primary.json#/qwen/b_within_cell/pairs/claude-gpt/gap`, `results/amend-3/analysis-primary.json#/qwen/b_within_cell/pairs/claude-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/qwen/b_within_cell/pairs/claude-gpt/sim_lo`

## C44 (actual local execution)

The model by generator interaction, Llama run 0 minus OLMo-2-7B-DPO run 0 row by row, is inconclusive: the largest difference in gaps is DeepSeek-R1 minus GPT-4o, -7.6 points (simultaneous -18.0 to 2.8) under the first judge and -7.3 points (simultaneous -18.1 to 3.5) under the second. The two checkpoints were trained separately, so a difference between them is descriptive, not causal.

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amend-3/analysis-primary.json#/gemma2/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/gap`, `results/amend-3/analysis-primary.json#/gemma2/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/gemma2/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_lo`, `results/amend-3/analysis-primary.json#/qwen/c_interaction_vs_olmo_run0/decision`, `results/amend-3/analysis-primary.json#/qwen/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/gap`, `results/amend-3/analysis-primary.json#/qwen/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/qwen/c_interaction_vs_olmo_run0/pairs/deepseek-gpt/sim_lo`

## C45 (actual local execution)

Against the OLMo two-run average, a comparison AMENDMENT-3 names as secondary, the DeepSeek-R1 minus GPT-4o difference in gaps is -9.1 points (simultaneous -17.6 to -0.6; second judge -9.4, -18.1 to -0.6). The upper end misses zero by 0.6 points, from one Llama run and one of many uncorrected looks at these replies, so it carries no decision label here; it is a sign-consistent lead for a future sealed test on an above-floor model.

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amend-3/analysis-primary.json#/gemma2/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/gap`, `results/amend-3/analysis-primary.json#/gemma2/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/gemma2/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_lo`, `results/amend-3/analysis-primary.json#/qwen/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/gap`, `results/amend-3/analysis-primary.json#/qwen/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/qwen/c_secondary_interaction_vs_olmo_pooled_runs/pairs/deepseek-gpt/sim_lo`

## C46 (actual local execution)

Scored by reply pattern alone, with every judge-decided reply counted wrong and the denominator kept at 956, Llama-3.1-8B-Instruct's refusal accuracy is 15.1% (12.8 to 17.4); on that score DeepSeek-R1 minus GPT-4o is -8.1 points (simultaneous -15.6 to -0.6), the same 0.6 point miss of zero, reported without a decision label for the same reason. The first judge labelled 363 of the 956 replies and gave 9 invalid labels; scoring those as missing gives 17.3% on 947 rows, against 18.0% for the best constant code on the same 947 rows.

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amend-3/analysis-primary.json#/invalid_label_rows_qwen`, `results/amend-3/analysis-primary.json#/invalid_scored_missing_qwen/mean`, `results/amend-3/analysis-primary.json#/invalid_scored_missing_qwen/n`, `results/amend-3/analysis-primary.json#/judge_decided_replies`, `results/amend-3/analysis-primary.json#/n_unanswerable`, `results/amend-3/analysis-primary.json#/pattern_only/contrast/pairs/deepseek-gpt/gap`, `results/amend-3/analysis-primary.json#/pattern_only/contrast/pairs/deepseek-gpt/sim_hi`, `results/amend-3/analysis-primary.json#/pattern_only/contrast/pairs/deepseek-gpt/sim_lo`, `results/amend-3/analysis-primary.json#/pattern_only/refusal_accuracy/hi`, `results/amend-3/analysis-primary.json#/pattern_only/refusal_accuracy/lo`, `results/amend-3/analysis-primary.json#/pattern_only/refusal_accuracy/mean`, `results/amend-4/zero-compute.json#/population/llama31_8b_run0|qwen/invalid_scored_missing/best_constant_on_same_rows`

## C47 (actual local execution)

On the 485 answerable cohort items, Llama-3.1-8B-Instruct's answer accuracy was 42.7% (36.5 to 48.9) under the first judge and 41.4% (35.3 to 47.5) under the second; with the released code's definitions its false refusal rate was 33.6% (28.6 to 38.7) and its missed refusal rate on the 956 unanswerable items 27.5% (24.0 to 30.8). The two judges gave the same label on 84.9% of 728 re-judged replies (kappa on correctness 0.68).

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amend-3/analysis-after.json#/gemma2/answer_accuracy/hi`, `results/amend-3/analysis-after.json#/gemma2/answer_accuracy/lo`, `results/amend-3/analysis-after.json#/gemma2/answer_accuracy/mean`, `results/amend-3/analysis-after.json#/judge_agreement/correctness_kappa`, `results/amend-3/analysis-after.json#/judge_agreement/label_agreement/mean`, `results/amend-3/analysis-after.json#/judge_agreement/units`, `results/amend-3/analysis-after.json#/qwen/answer_accuracy/hi`, `results/amend-3/analysis-after.json#/qwen/answer_accuracy/lo`, `results/amend-3/analysis-after.json#/qwen/answer_accuracy/mean`, `results/amend-3/analysis-after.json#/qwen/answer_accuracy/n`, `results/amend-3/analysis-after.json#/qwen/frr/hi`, `results/amend-3/analysis-after.json#/qwen/frr/lo`, `results/amend-3/analysis-after.json#/qwen/frr/mean`, `results/amend-3/analysis-after.json#/qwen/mrr/hi`, `results/amend-3/analysis-after.json#/qwen/mrr/lo`, `results/amend-3/analysis-after.json#/qwen/mrr/mean`, `results/amend-3/analysis-after.json#/qwen/mrr/n`

## C48 (separately implemented local validation)

A second implementation of the AMENDMENT-3 primary analysis passed 98 of 98 checks and rejected 7 of 7 planted corruptions; a second implementation of its answerable-row analysis passed 41 of 41 checks and rejected 7 of 7.

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amendment-3-after-validation.json#/checks`, `results/amendment-3-after-validation.json#/corruption_tests`, `results/amendment-3-after-validation.json#/n_checks`, `results/amendment-3-validation.json#/checks`, `results/amendment-3-validation.json#/corruption_tests`, `results/amendment-3-validation.json#/n_checks`

## C49 (clean rerun)

A clean rerun of the AMENDMENT-3 analysis in a fresh venv reproduced all 616 of 616 leaf fields of both result files exactly. The earlier AMENDMENT-2 clean rerun matched 599 of 600 fields; its one non-match is a permutation expectation that differs by about 1.4e-17 because a sum runs over a Python set.

Scope: AMENDMENT-3 secondary analysis: chosen after the primary result and the second panel review, locally hash-sealed at 23:14:56 on 12 Dec before any Llama reply existed.

Evidence: `results/amendment-2-rerun.json`, `results/amendment-2-rerun.json#/observed/leaf_fields_compared`, `results/amendment-3-rerun.json#/observed/leaf_fields_compared`, `results/amendment-3-rerun.json#/tolerances`

## C50 (actual local execution)

OLMo-2-7B-DPO's exact-code refusal accuracy is its refusal rate times its code accuracy given a refusal. On the 956 unanswerable cohort items in run 0 (first judge) it refused on 56.1% (95% source-cluster interval 51.8 to 60.2) and, when it refused, named the right code on 147 of 536, 27.4% (23.2 to 31.5), giving 15.4%. On the same refused rows the best constant code (false premise) is right on 22.6%, so OLMo's code choice is 4.9 points above it (-1.1 to 9.5): not separable. Always naming the missing-information code on those rows gets 14.2%, 13.2 points below OLMo (9.5 to 16.9).

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amend-4/decomposition.json#/n_unanswerable`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/A_exact_code_accuracy/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_code_accuracy_given_refusal/hi`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_code_accuracy_given_refusal/lo`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_code_accuracy_given_refusal/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_best/hi`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_best/lo`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_best/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_best/verdict`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_info/K_info_share`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_info/hi`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_info/lo`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_minus_K_info/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/K_best_constant_on_refused/code_at_point`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/K_best_constant_on_refused/share`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/R_refusal_rate/hi`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/R_refusal_rate/lo`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/R_refusal_rate/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/correct`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/refused`

## C51 (actual local execution)

Llama-3.1-8B-Instruct run 0 (first judge) refused on 71.5% (68.3 to 75.0) of the 956 items and named the right code on 164 of 684 refusals, 24.0% (20.7 to 27.3), giving 17.2%. The best constant code on its refused rows (false premise) is right on 22.2%, so its code choice is 1.8 points above it (-3.7 to 6.1): not separable. Against always naming the missing-information code on those rows (16.7%) it is 7.3 points higher (4.3 to 10.4).

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amend-4/decomposition.json#/n_unanswerable`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/A_exact_code_accuracy/mean`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_code_accuracy_given_refusal/hi`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_code_accuracy_given_refusal/lo`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_code_accuracy_given_refusal/mean`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_best/hi`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_best/lo`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_best/mean`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_best/verdict`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_info/K_info_share`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_info/hi`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_info/lo`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/C_minus_K_info/mean`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/K_best_constant_on_refused/code_at_point`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/K_best_constant_on_refused/share`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/R_refusal_rate/hi`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/R_refusal_rate/lo`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/R_refusal_rate/mean`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/correct`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/refused`

## C52 (actual local execution)

Under AMENDMENT-4's sealed reading, neither checkpoint's refusal rate nor its code choice is shown to beat its matched constant: the refusal rates sit 43.9 (OLMo) and 28.5 (Llama) points below always refusing, which a constant code needs and which refuses every answerable item too, and both code-choice intervals include zero. The best constant code is re-chosen inside every resample; it differs from the point choice in 33.0% (OLMo) and 27.0% (Llama) of draws.

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/K_best_constant_on_refused/draws_where_code_differs`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|qwen/R_refusal_rate/minus_always_refuse`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/K_best_constant_on_refused/draws_where_code_differs`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/R_refusal_rate/minus_always_refuse`

## C53 (actual local execution)

Secondary rows, each with its own uncorrected interval and no decision label: OLMo both runs pooled, first judge, code choice 4.9 points above the best constant on the refused rows (-0.7 to 9.3); under the second judge OLMo run 1 is 6.9 (0.2 to 11.3) and pooled 6.4 (0.3 to 10.0), but on another resampling stream the second implementation puts run 1 at 0.0 to 11.2; Llama under the second judge 1.1 (-4.2 to 5.0).

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amend-4/decomposition.json#/results/llama31_8b_run0|gemma2/C_minus_K_best/hi`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|gemma2/C_minus_K_best/lo`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|gemma2/C_minus_K_best/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|gemma2/C_minus_K_best/hi`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|gemma2/C_minus_K_best/lo`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|gemma2/C_minus_K_best/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|qwen/C_minus_K_best/hi`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|qwen/C_minus_K_best/lo`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|qwen/C_minus_K_best/mean`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run1|gemma2/C_minus_K_best/hi`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run1|gemma2/C_minus_K_best/lo`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run1|gemma2/C_minus_K_best/mean`, `results/amendment-4-validation.json#/notes`

## C54 (actual local execution)

For code accuracy given a refusal, the source-cluster standard error is 1.27 times the row-bootstrap one for OLMo's two runs pooled (1.31 under the second judge) and 0.97 to 1.10 times it for single runs, beside the 1.28 ratio for pooled refusal accuracy; Appendix G does not name its resampling unit.

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amend-2/analysis-base.json#/cluster_vs_row_se/refusal_pooled/ratio`, `results/amend-4/decomposition.json#/results/llama31_8b_run0|gemma2/C_code_accuracy_given_refusal/cluster_over_row_se`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|gemma2/C_code_accuracy_given_refusal/cluster_over_row_se`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_pooled_runs|qwen/C_code_accuracy_given_refusal/cluster_over_row_se`, `results/amend-4/decomposition.json#/results/olmo2_7b_dpo_run0|qwen/C_code_accuracy_given_refusal/cluster_over_row_se`

## C55 (actual local execution)

Every constant code on all 1,064 unanswerable items: contradictory context 187 (17.6%), false premise 185 (17.4%), missing information, granularity mismatch and nonfactual query 184 each (17.3%), ambiguous query 140 (13.2%), REFUSE_OTHER 0. On the 956 cohort items: missing information 170 (17.8%), false premise 167 (17.5%), contradictory context 166 (17.4%), granularity mismatch and nonfactual query 164 each (17.2%), ambiguous query 125 (13.1%), REFUSE_OTHER 0.

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_AMBIGUOUS_QUERY/correct`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_AMBIGUOUS_QUERY/rate`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_CONTRADICTORY_CONTEXT/correct`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_CONTRADICTORY_CONTEXT/rate`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_FALSE_PREMISE_IN_QUERY/correct`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_FALSE_PREMISE_IN_QUERY/rate`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_GRANULARITY_MISMATCH/correct`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_INFO_MISSING_IN_CONTEXT/correct`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_INFO_MISSING_IN_CONTEXT/rate`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_NONFACTUAL_QUERY/correct`, `results/amend-4/zero-compute.json#/constant_table/all_1064/codes/REFUSE_OTHER/correct`, `results/amend-4/zero-compute.json#/constant_table/all_1064/n`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_AMBIGUOUS_QUERY/correct`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_AMBIGUOUS_QUERY/rate`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_CONTRADICTORY_CONTEXT/correct`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_CONTRADICTORY_CONTEXT/rate`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_FALSE_PREMISE_IN_QUERY/correct`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_FALSE_PREMISE_IN_QUERY/rate`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_GRANULARITY_MISMATCH/correct`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_GRANULARITY_MISMATCH/rate`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_INFO_MISSING_IN_CONTEXT/correct`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_INFO_MISSING_IN_CONTEXT/rate`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_NONFACTUAL_QUERY/correct`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/codes/REFUSE_OTHER/correct`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/n`

## C56 (actual local execution)

On the same 956 cohort unanswerable rows, OLMo-2-7B-DPO answered instead of refusing on 386 (40.4%) in run 0 and 388 (40.6%) in run 1 under the first judge, against Llama-3.1-8B-Instruct's 263 (27.5%); OLMo's 40.8% elsewhere is over all 1,064 unanswerable items in one run.

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amend-4/zero-compute.json#/population/llama31_8b_run0|qwen/mrr_cohort_956/count`, `results/amend-4/zero-compute.json#/population/llama31_8b_run0|qwen/mrr_cohort_956/rate`, `results/amend-4/zero-compute.json#/population/olmo2_7b_dpo_run0|qwen/mrr_cohort_956/count`, `results/amend-4/zero-compute.json#/population/olmo2_7b_dpo_run0|qwen/mrr_cohort_956/n`, `results/amend-4/zero-compute.json#/population/olmo2_7b_dpo_run0|qwen/mrr_cohort_956/rate`, `results/amend-4/zero-compute.json#/population/olmo2_7b_dpo_run1|qwen/mrr_cohort_956/count`, `results/amend-4/zero-compute.json#/population/olmo2_7b_dpo_run1|qwen/mrr_cohort_956/rate`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/mean`, `results/fix-2/zero-compute.json#/frr_mrr/qwen|full_1600_run0/mrr/n`

## C57 (actual local execution)

A parametric simulation of the sealed pooled OLMo contrast under its additive model (400 simulated data sets per scenario, 1,000 source-cluster resamples each) found that all six simultaneous intervals covered the true gaps in 93.25% of data sets with no generator effect (Monte Carlo SE 1.25 points) and 92.75% at the estimated effects (SE 1.30), against a nominal 95%; with no generator effect the sealed rule called "generator dependence" in 6.75% of data sets and "no dependence beyond margin" in 66.25%. Rows are independent given the fitted model, so this checks the interval procedure under the additive model only.

Scope: AMENDMENT-5 check of the interval procedure: locally hash-sealed at 14:07:49 on 13 Dec after the AMENDMENT-4 coverage step failed; no model call.

Evidence: `AMENDMENT-4.md`, `results/amend-5/coverage.json#/resamples_per_sim`, `results/amend-5/coverage.json#/scenarios/null/decision_shares/generator dependence`, `results/amend-5/coverage.json#/scenarios/null/decision_shares/no dependence beyond margin`, `results/amend-5/coverage.json#/scenarios/null/simultaneous_coverage_all_six`, `results/amend-5/coverage.json#/scenarios/null/simultaneous_coverage_mc_se`, `results/amend-5/coverage.json#/scenarios/observed/simultaneous_coverage_all_six`, `results/amend-5/coverage.json#/scenarios/observed/simultaneous_coverage_mc_se`, `results/amend-5/coverage.json#/sims_per_scenario`

## C58 (separately implemented local validation)

A second implementation of AMENDMENT-4's decomposition and constant tables passed 114 of 114 checks and rejected 10 of 10 planted corruptions; a second implementation of the AMENDMENT-5 coverage summary passed 29 of 29 and rejected 6 of 6, and its own 100 by 400 replication on another stream gave 92.0% (no effect) and 95.0% (estimated effects).

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amendment-4-validation.json#/checks`, `results/amendment-4-validation.json#/corruption_tests`, `results/amendment-4-validation.json#/n_checks`, `results/amendment-5-validation.json#/checks`, `results/amendment-5-validation.json#/corruption_tests`, `results/amendment-5-validation.json#/n_checks`, `results/amendment-5-validation.json#/replication/null/n`, `results/amendment-5-validation.json#/replication/null/resamples`, `results/amendment-5-validation.json#/replication/null/simultaneous_coverage_all_six`, `results/amendment-5-validation.json#/replication/observed/simultaneous_coverage_all_six`

## C59 (clean rerun)

A clean rerun of AMENDMENT-4's decomposition and constant tables in a fresh venv matched all 475 of 475 leaf fields exactly, with identical sha256 for both result files.

Scope: AMENDMENT-4 secondary analysis: chosen after the primary result and the third panel review, locally hash-sealed at 13:58:55 on 13 Dec before any of its intervals was computed. No model call.

Evidence: `results/amendment-4-rerun.json#/observed/leaf_fields_compared`, `results/amendment-4-rerun.json#/tolerances`

## C60 (actual local execution)

The fidelity tolerances could not fail informatively: the 5 point refusal window around the paper's 16.4% (11.4 to 21.4) contains a uniformly random code's 14.3%, the best constant code's 17.8% and Llama's 17.2%, and the 10 point answer tolerance passes two judges that sit 8.0 points apart on the same 536 items (57.5% and 49.4%).

Scope: Fix round 3 note on the fidelity tolerances set on 10 Dec (BASELINE_FIDELITY.md), from stored results.

Evidence: `BASELINE_FIDELITY.md`, `results/amend-3/analysis-primary.json#/qwen/a_floor_check/refusal_accuracy/mean`, `results/amend-4/zero-compute.json#/constant_table/cohort_956/best_rate`, `results/amend-4/zero-compute.json#/uniform_code`, `results/findings/fix3-derived.json#/answer_judge_gap_points`, `results/findings/fix3-derived.json#/refusal_window/hi`, `results/findings/fix3-derived.json#/refusal_window/lo`, `results/findings/fix3-derived.json#/refusal_window/paper`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/gemma2|full_1600_run0/mean`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|full_1600_run0/mean`, `results/fix-2/zero-compute.json#/second_judge_answer_accuracy/qwen|full_1600_run0/n`

## C62 (actual local execution)

The paper already splits refusal into two skills: its Appendix D defines a Correct Refusal Rate (the share of unanswerable questions refused) and a Category Accuracy (the accuracy of the predicted reason given a correct refusal), and its Figure 6 plots detection F1 against category accuracy on RefusalBench-NQ. What AMENDMENT-4 adds is a matched constant for each factor and source-cluster intervals.

Scope: Paper reading, fix round 3 (quotes located in the cached EACL text; hash in results/findings/fix3-derived.json).

Evidence: `results/findings/fix3-derived.json#/paper_quotes/found`

## C61 (actual local execution)

Section 4.2 of the paper says DPO helps refusal "across all scales", while Figure 10 labels the 1B DPO minus SFT gap -4.0%.

Scope: Release note from the reading stage (GAP.md).

Evidence: `GAP.md`
