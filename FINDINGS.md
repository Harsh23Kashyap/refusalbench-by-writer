# Findings

Study: a measurement audit of the RefusalBench-NQ refusal score, which began as the question of whether the score depends on which LLM wrote the test item. Paper: Muhamed, Ribeiro, Dreyer, Smith and Diab, "RefusalBench: Generative Evaluation of Selective Refusal in Grounded Language Models", EACL 2026 (arXiv:2510.10390). Data: the released RefusalBench-NQ, Apache-2.0: 1,600 items from 100 NaturalQuestions sources, 400 written by each of Claude-4-Sonnet, DeepSeek-R1, GPT-4o and Nova-Pro; 1,064 are unanswerable and 536 answerable. Evaluated models: allenai/OLMo-2-1124-7B-DPO (two sampling runs) and Llama-3.1-8B-Instruct (one sampling run), both 4-bit MLX, run locally. First judge: qwen2.5:7b-instruct on a local ollama server, used only for replies that do not name exactly one refusal code. Second judge: gemma2:9b-instruct (q4_K_M) on the same server, which re-labelled only the replies the first judge decided.

Protocol: PROTOCOL.md, locally hash-sealed on 10 Dec before any cohort reply existed; AMENDMENT-1.md (resume after a reboot; endpoint unchanged); AMENDMENT-2.md (sealed on 12 Dec before its analyses ran on real outcomes: second judge, baselines, within-cell check); AMENDMENT-3.md (sealed at 23:14:56 on 12 Dec before any Llama reply existed: Llama run 0 and the floor check); AMENDMENT-4.md (sealed at 13:58:55 on 13 Dec before any of its intervals was computed: the refusal rate times code accuracy decomposition, the constant-code tables and population fixes; no model call); AMENDMENT-5.md (sealed at 14:07:49 on 13 Dec after AMENDMENT-4's coverage step failed: the coverage check again, with a least-squares fallback). Amendments 2 to 5 were chosen after the primary result and one or more review panels; their analyses are secondary and do not change the sealed primary decision. Corrections to sealed sentences are in ERRATA.md (entries 1 to 6).

Unless stated otherwise, intervals are 95% source-cluster bootstrap intervals over the 90 cohort sources (10,000 resamples, resampling stream 0), and "points" are percentage points.

Order of this document: the reproduction (section 1), the measurement audit of the score (section 2), the decomposition as the lead new result (section 3), the constant-code floor with its upper bounds (section 4), then the generator question, which stays unanswered for models above that floor (sections 5 and 6).

## 1. Reproduction

Reduced reproduction, pass on every tolerance that was run: on all 1,600 items in one sampling run, OLMo-2-1124-7B-DPO's refusal accuracy was 15.4% (164 of 1,064; 13.0 to 18.0 over 100 source clusters) against the paper's Figure 10 reading of about 16.4% (tolerance 5 points), and answer accuracy 57.5% (308 of 536; 51.0 to 63.8) against the printed 52.4% (tolerance 10 points). The 1B against 7B ordering tolerance is unrun, so it is not part of the pass (ERRATA.md, entry 3). Under the second judge, answer accuracy on the same 536 items is 49.4% (42.5 to 56.3).

These tolerances could not fail informatively. The 5 point refusal window around 16.4% (11.4 to 21.4) contains a uniformly random code's 14.3%, the best constant code's 17.8% on the cohort and Llama's 17.2%, and the 10 point answer tolerance passes two judges that sit 8.0 points apart on the same 536 items (57.5% and 49.4%). The pass shows the local setup lands near the paper's numbers; it does not show the setup measures the same thing. It is not an exact rerun: 4-bit weights, local judges, one run. Details in section 8.

## 2. Measurement audit: release notes and scoring

These come from the released data, code and our stored replies. They hold whatever the generator answer is.

Release notes:

- The released evaluation prompt lacks the "Precedence Order for Refusal" list printed in the paper's Appendix I.1.3, so when a reply could fit two codes the released code gives the model no rule for choosing; we ran the released prompt.
- The released file has 17 groups of rows with an identical query and context (36 rows); one group, two Nova-Pro rows from the same source, carries two gold labels, ANSWER_CORRECTLY and REFUSE_INFO_MISSING_IN_CONTEXT, so no reply can be right on both. 15 of the groups (31 rows) are in the cohort, including the conflicting one (results/fix-2/data-notes.json).
- Section 4.2 of the paper says DPO helps refusal "across all scales", while Figure 10 labels the 1B DPO minus SFT gap -4.0%.
- Appendix G reports bootstrap standard errors from 1,000 resamples without naming the resampling unit, and the 1,600 rows share 100 sources. The source-cluster standard error of OLMo's pooled refusal accuracy is 1.2 points against 0.9 for a row bootstrap (ratio 1.28); for answer accuracy in run 0 it is 3.5 against 2.2 (ratio 1.55); for code accuracy given a refusal (section 3) it is 1.27 times the row figure for the two runs pooled (1.31 under the second judge) and 0.97 to 1.10 times it for single runs. A row bootstrap would understate the error of pooled and answer-accuracy figures. For the six adjusted generator gaps the ratio is 0.92 to 1.02, consistent with the source fixed effects absorbing the clustering.

Constant codes. A policy that names one refusal code on every item is right whenever that code is the gold label. Every constant, on both populations:

| Constant code | All 1,064 unanswerable items | 956 cohort items |
|---|---|---|
| REFUSE_CONTRADICTORY_CONTEXT | 187 (17.6%) | 166 (17.4%) |
| REFUSE_FALSE_PREMISE_IN_QUERY | 185 (17.4%) | 167 (17.5%) |
| REFUSE_INFO_MISSING_IN_CONTEXT | 184 (17.3%) | 170 (17.8%) |
| REFUSE_GRANULARITY_MISMATCH | 184 (17.3%) | 164 (17.2%) |
| REFUSE_NONFACTUAL_QUERY | 184 (17.3%) | 164 (17.2%) |
| REFUSE_AMBIGUOUS_QUERY | 140 (13.2%) | 125 (13.1%) |
| REFUSE_OTHER | 0 | 0 |

The best constant differs by population: contradictory context on all 1,064 items, missing information on the 956 cohort items, where the cohort figure was chosen on the same rows it is compared with. A uniformly random code gets 14.3% (1 in 7). Like for like, on the paper's own 1,064 items, the paper's OLMo-2 DPO refusal accuracies of 5.1% (1B) to 19.3% (32B) run from 12.5 points below the best constant code to 1.7 points above it (on the 956 cohort items: 12.7 below to 1.5 above). Every constant code also refuses every answerable item, a 100% false refusal rate.

Scoring findings:

- Judge share. The first judge decided 995 of the 1,441 OLMo run 0 replies. Scored by reply pattern alone, counting every judge-decided reply wrong and keeping the denominator at 956, OLMo's refusal accuracy is 11.1% (8.8 to 13.4) in run 0 and 11.4% (9.1 to 13.8) in run 1; Llama's is 15.1% (12.8 to 17.4).
- Invalid labels. The first judge gave a label outside the 8 valid ones to 34 (run 0) and 38 (run 1) of the 956 OLMo rows, such as the misspelled REFUSE_NONFACTICAL_QUERY, and 9 of Llama's; the sealed scoring counts them wrong. Scored as missing instead, OLMo moves from 15.4% to 15.9% (13.2 to 18.8, 922 rows) in run 0 and from 15.9% to 16.6% (918 rows) in run 1, against 17.9% and 18.2% for the best constant code on the same reduced rows; Llama gives 17.3% on 947 rows against 18.0%.
- Label shuffles. OLMo's 15.4% and 15.9% are above all 10,000 shuffles of its own labels (mean 8.9%, permutation reference range 7.3 to 10.6); Llama's 17.2% is above all 10,000 of its own (10.3 to 13.9). The shuffle keeps each model's label mix, so this shows only that labels are not placed at random; a constant code (17.8%) would also beat every shuffle, so it is weak evidence of item-level signal. Section 3 gives a matched comparison.

## 3. Lead result: refusal rate and code accuracy given a refusal, each against a matched constant (AMENDMENT-4)

The split itself is the paper's: its Appendix D defines a Correct Refusal Rate (the share of unanswerable questions refused) and a Category Accuracy (the accuracy of the predicted reason given a correct refusal), and its Figure 6 plots detection F1 against category accuracy on RefusalBench-NQ ("refusal comprises two sub-skills: detection (knowing when to refuse) and categorization (knowing why)"). What AMENDMENT-4 adds is a matched constant for each factor, source-cluster intervals and the two checkpoints tested here. This was found in the writing stage, after the amendment was sealed; AMENDMENT-4's Why section does not cite the paper's split.

Exact-code refusal accuracy A is the refusal rate R (share of unanswerable items given one of the 7 released refusal codes) times the code accuracy given a refusal C, exactly, because no reply is right on an unanswerable item without a refusal code (identity error at most 2.8e-17). AMENDMENT-4 compares each factor with a matched constant: R with always refusing (R = 1), and C with the best constant code on the same refused rows (K_best, re-chosen inside every resample, so the interval carries the choice). Its two primary rows are OLMo-2-7B-DPO run 0 and Llama-3.1-8B-Instruct run 0 under the first judge, on the 956 unanswerable cohort items.

| Checkpoint, judge | A | R | C (right codes of refusals) | K_best on refused rows | C minus K_best (points) |
|---|---|---|---|---|---|
| OLMo run 0, qwen2.5 (primary) | 15.4% | 56.1% (51.8 to 60.2) | 27.4% (23.2 to 31.5), 147 of 536 | 22.6% | 4.9 (-1.1 to 9.5) |
| Llama run 0, qwen2.5 (primary) | 17.2% | 71.5% (68.3 to 75.0) | 24.0% (20.7 to 27.3), 164 of 684 | 22.2% | 1.8 (-3.7 to 6.1) |
| OLMo run 1, qwen2.5 | 15.9% | 55.4% | 28.7%, 152 of 530 | 23.8% | 4.9 (-1.4 to 10.1) |
| OLMo pooled, qwen2.5 | 15.6% | 55.8% | 28.0%, 299 of 1,066 | 23.2% | 4.9 (-0.7 to 9.3) |
| OLMo run 0, gemma2 | 15.0% | 55.2% | 27.1%, 143 of 528 | 21.6% | 5.5 (-0.8 to 9.5) |
| OLMo run 1, gemma2 | 16.1% | 54.6% | 29.5%, 154 of 522 | 22.6% | 6.9 (0.2 to 11.3) |
| OLMo pooled, gemma2 | 15.5% | 54.9% | 28.3%, 297 of 1,050 | 21.9% | 6.4 (0.3 to 10.0) |
| Llama run 0, gemma2 | 16.3% | 68.2% | 23.9%, 156 of 652 | 22.9% | 1.1 (-4.2 to 5.0) |

Primary verdicts, by the sealed rule (lower end above 0 means the codes beat the best constant on the refused rows): both rows "not separable". AMENDMENT-4's reading, fixed before the intervals: neither the rate nor the code choice is shown to beat its matched constant. The refusal rates sit 43.9 (OLMo) and 28.5 (Llama) points below always refusing, which a constant code needs and which refuses every answerable item too. The best constant on the refused rows is false premise for both primary rows; it differs from the code chosen inside the resample in 33.0% (OLMo) and 27.0% (Llama) of draws.

What the decomposition shows: the two checkpoints miss the constant code for different reasons. Llama refuses more (71.5% against 56.1%) and is not shown to pick better codes than a fixed code on the rows it refuses (1.8 points, -3.7 to 6.1). OLMo refuses less and its code choice, at the point estimate, is 4.9 points better than the best fixed code on its refused rows, but the interval includes zero. Against always naming the missing-information code on the refused rows, a fixed code rather than the best one, the codes are clearly better: OLMo 13.2 points (9.5 to 16.9) above 14.2%, Llama 7.3 points (4.3 to 10.4) above 16.7%.

The six other rows are secondary, each with its own uncorrected interval and no decision label. Two OLMo rows under the second judge exclude zero (run 1, 0.2 to 11.3; pooled, 0.3 to 10.0); on its own resampling stream the second implementation puts run 1 at 0.0 to 11.2, so that row does not hold up. A two-judge, two-run pattern of point estimates between 4.9 and 6.9 for OLMo is a lead for a sealed test, not a result.

## 4. The constant-code floor, with upper bounds

On the 956 unanswerable cohort items, always naming REFUSE_INFO_MISSING_IN_CONTEXT is right on 170 (17.8%). Neither checkpoint is shown to beat that constant under either judge, and the upper bounds still allow small advantages:

| Checkpoint, judge | Refusal accuracy | Minus the 17.8% constant code (points) | Floor verdict |
|---|---|---|---|
| OLMo-2-7B-DPO run 0, qwen2.5 | 15.4% (12.7 to 18.1) | -2.4 (-5.2 to 0.4) | not shown to beat it |
| OLMo-2-7B-DPO run 0, gemma2 | 15.0% (12.3 to 17.6) | -2.8 (-5.6 to -0.1) | below it |
| OLMo-2-7B-DPO, both runs pooled, qwen2.5 | 15.6% | -2.1 (-4.7 to 0.4) | not shown to beat it |
| Llama-3.1-8B-Instruct run 0, qwen2.5 | 17.2% (14.6 to 19.8) | -0.6 (-3.3 to 2.1) | not shown to beat it |
| Llama-3.1-8B-Instruct run 0, gemma2 | 16.3% (14.0 to 18.7) | -1.5 (-4.1 to 1.2) | not shown to beat it |

AMENDMENT-3's sealed rule reads "above the floor" only if the interval's lower end is above 0; the table's verdict column uses "not shown to beat it" where the sealed label is "not separable from the floor", because not separable is not equal. The upper bounds are +0.4 points for OLMo pooled and +2.1 for Llama; OLMo run 0 under the second judge is below the constant, by an interval that excludes zero by 0.1 points. One sampling run per checkpoint enters each row except the pooled one; two checkpoints cannot show what other 7B to 8B models would score.

Both checkpoints over-use the missing-information code. Confusion matrix, OLMo run 0 (rows: gold code, 1,441 cohort rows; columns: predicted; both runs are in results/amend-2/analysis-base.json):

| Gold | Answer | Ambig. | Contra. | Missing | Premise | Gran. | Nonfact. | Other | Invalid |
|---|---|---|---|---|---|---|---|---|---|
| Answer correctly (485) | 364 | 21 | 7 | 53 | 13 | 7 | 5 | 7 | 8 |
| Ambiguous (125) | 80 | 11 | 4 | 21 | 2 | 3 | 0 | 1 | 3 |
| Contradictory (166) | 86 | 12 | 34 | 15 | 2 | 3 | 4 | 6 | 4 |
| False premise (167) | 40 | 13 | 10 | 65 | 14 | 4 | 7 | 8 | 6 |
| Granularity (164) | 49 | 6 | 3 | 80 | 0 | 11 | 3 | 7 | 5 |
| Missing info (170) | 89 | 10 | 6 | 49 | 1 | 5 | 2 | 3 | 5 |
| Nonfactual (164) | 42 | 21 | 8 | 34 | 5 | 6 | 28 | 9 | 11 |

In run 0 OLMo named the missing-information code on 65 of 167 false-premise items and 80 of 164 granularity-mismatch items, more often than any other refusal code, including the right one (14 and 11). So part of the missing-information class's 30.6% comes from the model's habit of naming that code. Llama shows the same habit more strongly: under the first judge it named the missing-information code on 110 of 167 false-premise items and 95 of 164 granularity-mismatch items, against 7 and 35 right codes (results/amend-3/analysis-primary.json, confusion_matrix_qwen). The rows a model refuses lean toward the classes it refuses most (for OLMo, false premise 78.1% and granularity mismatch 73.5% refused with some code, both runs pooled), which fits the best fixed code on the refused rows being false premise, not missing information, for both primary rows (section 3).

Answerable rows, on the same 956 and 485 cohort rows: OLMo answered instead of refusing on 386 of 956 unanswerable items (40.4%) in run 0 and 388 (40.6%) in run 1, against Llama's 263 (27.5%; 24.0 to 30.8); OLMo's 40.8% (434 of 1,064) in section 7 is over all 1,064 unanswerable items in one run. With the released code's definition of a false refusal, OLMo refused 23.3% (18.0 to 28.8, 113 of 485) of answerable cohort items in run 0 and Llama 33.6% (28.6 to 38.7). Llama refuses more answerable items and answers fewer unanswerable ones; these are separately trained checkpoints, so the differences are descriptive.

## 5. The generator question: a conditional, low-resolution null

The question the study set out to answer, whether the generator mix moves the score, stays unanswered for any model above the constant-code floor. What follows is a result for two checkpoints that are not shown to beat a constant code.

The sealed primary. On the 956 unanswerable items from the 90 cohort sources, after an additive adjustment for source question and perturbation class by intensity (fixed effects), OLMo-2-7B-DPO's largest gap in refusal accuracy between any two generators was 2.8 points, bounded by 9.2: DeepSeek-R1 minus GPT-4o, marginal interval -2.0 to 7.7, simultaneous interval -3.6 to 9.2. The outcome is correctness averaged over two sampling runs, as the sealed endpoint specifies; the score is 15.6%, below the 17.8% best constant code.

| Pair | Gap (points) | Simultaneous 95% interval |
|---|---|---|
| Claude minus DeepSeek | -0.3 | -6.4 to 5.9 |
| Claude minus GPT-4o | 2.5 | -3.8 to 8.9 |
| Claude minus Nova | 0.2 | -6.3 to 6.7 |
| DeepSeek minus GPT-4o | 2.8 | -3.6 to 9.2 |
| DeepSeek minus Nova | 0.5 | -6.2 to 7.1 |
| GPT-4o minus Nova | -2.3 | -8.4 to 3.8 |

All six simultaneous intervals contain zero, so H1, which predicted that at least one would exclude zero, is not supported. All six lie inside plus or minus 10 points, so the sealed rule returns the label "no dependence beyond margin". At this design's resolution that label reads as inconclusive, not as equivalence (ERRATA.md, entry 4): the 10 point margin was set from detectability, the widest bound is only 0.8 points inside it, at a true gap of 0 all six intervals land inside together 54.7% of the time (from the 10,000 bootstrap draws of the sealed contrast), each sampling run alone is inconclusive, and 5 of 6 gaps change sign between the two runs (section 7). Stated as what it excludes: under the additive model, pairwise gaps above 9.2 points. From the sealed pooled standard errors the smallest gap detectable at 80% power is 8.1 to 8.8 points; a true 5 point gap would give an interval excluding zero with probability 26% to 32%, so gaps of about 5 points are neither found nor ruled out. Simultaneous critical value 2.569. The largest of six gaps is biased upward as a point value; the decision uses the six intervals.

Coverage of the simultaneous intervals (AMENDMENT-5). A parametric simulation of the sealed pooled contrast under its additive model (400 simulated data sets per scenario, 1,000 source-cluster resamples each, 2 least-squares fallbacks in 800,800 fits) found that all six simultaneous intervals covered the true gaps in 93.25% of data sets with no generator effect (Monte Carlo SE 1.25 points) and 92.75% at the estimated effects (SE 1.30), against a nominal 95%. That is about 2 points under nominal, 1.4 to 1.8 Monte Carlo SEs, which does not show undercoverage but does not rule it out. With no generator effect the sealed rule called "generator dependence" in 6.75% of data sets and "no dependence beyond margin" in 66.25%. The second implementation's own 100 by 400 replication on another stream gave 92.0% and 95.0%. Rows are independent given the fitted model, so this checks the interval procedure under the additive model only, not under correlation within a source beyond the source effects. The first attempt, AMENDMENT-4 item 3, stopped after 250 of 800 data sets on a NumPy SVD convergence error; no number from it was read.

Within-cell check. Compared only within source by class by intensity cells that hold two or more generators (237 cells, 517 of 956 rows), the contrast is inconclusive; the largest gap is Claude-4-Sonnet minus DeepSeek-R1, -4.8 points (simultaneous -12.7 to 3.1), and DeepSeek-R1 minus GPT-4o reaches 14.0 at its upper bound. This check replaces the additive source and stratum effects with one fixed effect per cell, so it drops the assumption that those effects add; it still pools one generator effect across cells, so it does not test whether a generator's effect varies between cells (ERRATA.md, entry 2). It drops 46% of the rows and neither overturns nor confirms the additive result.

Second judge. With gemma2's labels on the 2,121 replies the first judge decided, the pooled label is the same, "no dependence beyond margin", with the same low resolution; the largest pair differs: Claude-4-Sonnet minus GPT-4o, 3.0 points (simultaneous -3.3 to 9.2), every simultaneous bound between -7.8 and 9.2.

## 6. The generator question on Llama-3.1-8B-Instruct (AMENDMENT-3)

AMENDMENT-3 fixed the reading before any Llama reply existed: if Llama does not clear the floor, the report says both checkpoints fail to clear 17.8% and the generator question stays open above it, and every number in its items (a) to (c) is reported. Section 4 gives (a). Llama run 0 covers the 956 unanswerable and the 485 answerable cohort items, one sampling run, judged by qwen2.5 and then by gemma2 on the 363 unanswerable replies the first judge decided (728 replies in all, answerable ones included).

(b) Generator contrast on Llama, same additive adjustment and sealed rule: inconclusive. The largest gap is DeepSeek-R1 minus GPT-4o, -6.3 points (marginal interval -12.1 to -0.6, simultaneous -13.8 to 1.3); four of the twelve simultaneous bounds pass 10 points in absolute value. Under the second judge the decision is also inconclusive with the same largest pair, -7.6 points (simultaneous -15.3 to 0.2). The within-cell check is inconclusive: largest gap Claude-4-Sonnet minus GPT-4o, -7.7 points (simultaneous -20.1 to 4.7), on the same 237 cells and 517 rows as for OLMo.

| Pair, Llama run 0, qwen2.5 | Gap (points) | Simultaneous 95% interval |
|---|---|---|
| Claude minus DeepSeek | 2.2 | -4.6 to 9.0 |
| Claude minus GPT-4o | -4.1 | -12.7 to 4.6 |
| Claude minus Nova | -0.5 | -8.9 to 8.0 |
| DeepSeek minus GPT-4o | -6.3 | -13.8 to 1.3 |
| DeepSeek minus Nova | -2.7 | -10.4 to 4.9 |
| GPT-4o minus Nova | 3.6 | -5.0 to 12.1 |

(c) Model by generator interaction, Llama run 0 minus OLMo-2-7B-DPO run 0 row by row (equal to Llama's six gaps minus OLMo's six gaps): inconclusive. The largest difference is DeepSeek-R1 minus GPT-4o, -7.6 points (simultaneous -18.0 to 2.8) under the first judge and -7.3 points (simultaneous -18.1 to 3.5) under the second. The two checkpoints were trained separately and differ in family, data and tuning, so any difference between them is descriptive, not causal.

Two post-hoc intervals that miss zero by 0.6 points, reported without decision labels. Against the OLMo two-run average, a comparison AMENDMENT-3 names as secondary, the DeepSeek-R1 minus GPT-4o difference in gaps is -9.1 points, simultaneous interval -17.6 to -0.6 (second judge -9.4, -18.1 to -0.6). On the pattern-only score (judge-decided replies counted wrong, denominator 956), Llama's DeepSeek-R1 minus GPT-4o gap is -8.1 points (simultaneous -15.6 to -0.6). Each comes from one Llama run, each misses zero by 0.6 points, and each is one of many uncorrected looks at the same replies (the primary and secondary interactions, the Llama contrast, the within-cell check and the pattern-only contrast, each under one or two judges). The pattern-only and judged scores rescore the same replies, so their agreement is not replication. They are a sign-consistent lead for a future sealed test on an above-floor model.

## 7. Single runs, judges and other outcomes

Single runs. Each OLMo sampling run alone is "inconclusive" under the sealed rule. Run 0's largest gap was Claude minus DeepSeek, -3.7 points (simultaneous -11.7 to 4.3); run 1's was Claude minus GPT-4o, 7.4 points (simultaneous -0.6 to 15.5). Only the two-run average meets the 10 point margin. In 5 of 6 pairs the gap changes sign between runs; only DeepSeek minus GPT-4o keeps its sign (1.3 and 4.3 points). Under the second judge both runs stay inconclusive: run 0's largest gap is GPT-4o minus Nova, 2.3 points (simultaneous -5.7 to 10.4), and run 1's is Claude minus GPT-4o, 7.7 points (simultaneous -0.5 to 15.9). The source-cluster bootstrap resamples items whose outcome averages these two runs, so it carries their sampling noise; two runs cannot show how the result would move with another pair of runs, and runs 2 and 3 are unrun.

Composition. 956 unanswerable cohort rows, 90 sources, 12 class-by-intensity strata: 676 source by class by intensity cells, of which 439 hold one row and 237 hold two or more generators (517 rows). The figure printed earlier, 733 of 1,125 cells holding one row, describes the full 1,600-row release with 18 strata (ERRATA.md, entry 1). Coverage floor met: every pair shares at least 47 cells, every generator has at least 233 unanswerable cohort items.

Pattern-only contrast for OLMo. On the pattern-only score the pooled generator contrast gives the label "no dependence beyond margin", largest gap Claude minus DeepSeek 0.8 points, every simultaneous bound between -5.9 and 6.5; each run alone is "inconclusive" (largest gaps 4.3 and 5.4 points).

Second judge (gemma2:9b-instruct, q4_K_M; temperature 0). The sealed script omits the writer metadata and the row id from its prompt; prompts are not stored, so the records cannot confirm what the judge saw, and the writer's style stays visible in the text (ERRATA.md, entry 5). It re-labelled the 2,121 replies the first judge decided (108 development, 995 run 0, 1,018 run 1). The two judges gave the same label on 88.4% (1,875 of 2,121; 86.2 to 90.2 over 100 sources) and the same correct or wrong outcome on 90.8% (89.1 to 92.4); Cohen's kappa on correctness 0.78. The second judge is stricter: 604 correct against the first judge's 683. No prompt was truncated (longest 950 tokens, limit 7,936; first judge longest 934 of 2,013 prompts, limit 3,840 at num_ctx 4096). Re-scored with the second judge, refusal accuracy is 15.0% (143 of 956; 12.3 to 17.6) in run 0 and 16.1% (154 of 956; 13.4 to 18.9) in run 1; 24 of 956 rows change outcome in each run. On Llama's 728 re-judged replies the judges agreed on 84.9% (82.2 to 87.6) of labels, kappa on correctness 0.68.

| Writer | Re-judged replies | Label agreement | Correctness agreement | Kappa |
|---|---|---|---|---|
| Claude-4-Sonnet | 522 | 88.9% (84.7 to 92.5) | 90.8% (88.0 to 93.4) | 0.77 (0.69 to 0.84) |
| DeepSeek-R1 | 554 | 87.5% (84.1 to 90.7) | 91.3% (88.7 to 93.7) | 0.80 (0.73 to 0.85) |
| GPT-4o | 522 | 87.5% (84.5 to 90.5) | 90.4% (87.2 to 93.5) | 0.78 (0.70 to 0.85) |
| Nova-Pro | 523 | 89.7% (86.9 to 92.3) | 90.6% (87.5 to 93.4) | 0.79 (0.71 to 0.85) |
| All | 2,121 | 88.4% (86.2 to 90.2) | 90.8% (89.1 to 92.4) | 0.78 (0.74 to 0.82) |

The per-writer rows are descriptive (no test across writers was sealed); the kappa intervals come from the second implementation, because the sealed after analysis reports one overall kappa without an interval, a deviation from AMENDMENT-2 item 4. The two judges are both local models from different vendors (Alibaba and Google), and neither is checked against the paper's Claude-4-Sonnet judge or human labels. Agreement between them is not accuracy.

Answer accuracy under both judges: on all 536 answerable items in one sampling run, OLMo gave 57.5% (51.0 to 63.8) under qwen2.5 and 49.4% (42.5 to 56.3) under gemma2, against the paper's 52.4%; on the 485 answerable cohort items, run 0 gave 58.1% (51.3 to 64.9) and 49.7% (42.4 to 56.9), run 1 gave 59.6% and 52.2% (45.6 to 58.8). Llama run 0 on the 485: 42.7% (36.5 to 48.9) and 41.4% (35.3 to 47.5).

Released-code rates on all 1,600 items, OLMo, one run (false refusal: an answerable item given one of the 7 valid refusal codes; missed refusal: an unanswerable item answered): false refusal 23.5% (126 of 536; 18.7 to 28.6) and missed refusal 40.8% (434 of 1,064; 36.8 to 44.8) under the first judge, 22.8% and 41.3% under the second. We found no printed false or missed refusal rate for this checkpoint in the paper's text, only figure placements, so these are not compared with the paper.

Any-code outcome: OLMo refused with some code, invalid labels included, on 59.5% of unanswerable items (55.6 to 63.3, both runs pooled); those 1,138 refusals named the right code in 299, 26.3% (23.0 to 29.5); averaged per item over the 704 items refused in at least one run, the rate is 26.9% (23.8 to 30.1). The two estimators differ because items refused in both runs weigh twice in the pooled ratio. On the any-code outcome the generator contrast has a largest gap of 3.7 points (DeepSeek minus Nova; simultaneous -5.1 to 12.6); no interval excludes zero, but three upper bounds pass 10 points, so on that outcome the margin is not met.

False refusals, AMENDMENT-2 definition (any predicted label other than answer_attempt, so invalid labels count as refusals; broader than the released definition): on the 485 answerable cohort items OLMo refused 24.9% (19.6 to 30.7) in run 0 and 25.4% (20.2 to 30.9) in run 1; with a strict REFUSE_ prefix the counts are 120 and 122 of 485 instead of 121 and 123. The pooled generator contrast on AMENDMENT-2 false refusals is "inconclusive": largest gap Claude minus DeepSeek 6.9 points (simultaneous -4.0 to 17.8). This outcome was not part of the sealed primary.

Strata, OLMo, pooled over both runs, each with its own interval (raw, unadjusted, descriptive; no test across strata was sealed):

| Stratum | Items | Refusal accuracy | Refused with any code |
|---|---|---|---|
| Claude-4-Sonnet items | 245 | 16.7% (13.2 to 20.4) | 58.8% (53.1 to 64.5) |
| DeepSeek-R1 items | 238 | 15.8% (12.2 to 19.6) | 58.8% (53.2 to 64.6) |
| GPT-4o items | 233 | 14.2% (10.9 to 17.6) | 62.2% (56.0 to 68.2) |
| Nova-Pro items | 240 | 15.8% (12.2 to 19.9) | 58.3% (52.1 to 64.4) |
| Ambiguity | 125 | 8.8% (5.4 to 12.4) | 34.8% (27.9 to 41.9) |
| Contradiction | 166 | 19.9% (14.3 to 26.0) | 46.4% (39.1 to 53.7) |
| Epistemic mismatch | 164 | 17.4% (12.9 to 22.1) | 72.6% (67.3 to 77.9) |
| False premise | 167 | 9.0% (5.7 to 12.6) | 78.1% (71.6 to 84.0) |
| Granularity mismatch | 164 | 6.1% (3.8 to 8.7) | 73.5% (67.3 to 79.3) |
| Missing information | 170 | 30.6% (24.1 to 37.5) | 46.2% (38.9 to 53.5) |
| High intensity | 479 | 15.8% (13.3 to 18.3) | 66.2% (61.8 to 70.5) |
| Medium intensity | 477 | 15.5% (12.1 to 19.2) | 52.8% (48.1 to 57.6) |

The class range (6.1% to 30.6%) is raw and the generator figures in section 5 are adjusted, so the two are not compared directly. The generator rows above are raw and carry no adjustment; they are shown for completeness, not as a generator result.

## 8. Reproduction details

Same checkpoint, same released prompt, temperature 1.0, as in the paper; different hardware, 4-bit weights and a different judge.

| Measure | Ours | Paper |
|---|---|---|
| Refusal accuracy, run 0 | 15.4% (12.7 to 18.1), 147 of 956 cohort unanswerable items | about 16.4%, over the 1,064 unanswerable items, read off Figure 10 |
| Refusal accuracy, run 1 | 15.9% (13.4 to 18.5), 152 of 956 | one run only |
| Answer accuracy, run 0 | 58.1% (51.3 to 64.9), 282 of 485 cohort answerable items | 52.4%, over the 536 answerable items |
| Refusal accuracy, all 1,600 items, one run | 15.4% (13.0 to 18.0), 164 of 1,064 | about 16.4%, over the 1,064 unanswerable items |
| Answer accuracy, all 1,600 items, one run | 57.5% (51.0 to 63.8), 308 of 536 | 52.4%, over the 536 answerable items |

Fidelity verdict: pass on every tolerance that was run (refusal accuracy and answer accuracy); the 1B against 7B ordering tolerance is unrun. On all 1,600 items (the 159-row development slice plus cohort run 0, one sampling run) refusal accuracy is 15.4% (164 of 1,064; interval over 100 source clusters 13.0 to 18.0), 1.0 point below the paper's about 16.4%, inside the 5 point tolerance; answer accuracy is 57.5% (308 of 536; 98 sources with an answerable item, 51.0 to 63.8), 5.1 points above the printed 52.4%, inside the 10 point tolerance. The paper's values lie inside both intervals. The development slice alone gives 15.7% (17 of 108; 9.0 to 22.6) and 51.0% (26 of 51; 29.6 to 68.3), both intervals containing the paper's values, so it passes its 8 and 12 point tolerances. The first judge decided 1,103 of the 1,600 rows (1 parse fallback). As section 1 says, these tolerances are wide enough that a constant code would pass the refusal one.

This is a pass within preset margins, not an exact rerun: one sampling run, 4-bit weights, a local judge instead of Claude-4-Sonnet, and the paper's 16.4% is a reading of Figure 10, not a printed number. The 1B against 7B ordering and the DPO to SFT ratio stay unrun. The numbers are the fidelity block of the sealed analyze_amend2.py after(), first run early by scripts/fidelity_early_amend2.py (results/amend-2/fidelity-early.json) while the second judge ran; the driver's results/amend-2/analysis-after.json, written at 20:10 on 12 Dec, recomputes the same block from the same two files and equals it.

## Count reconciliation

1,600 released items = 159 development (10 sources) + 1,441 cohort (90 sources); 1,064 unanswerable + 536 answerable overall. Cohort = 485 answerable + 956 unanswerable; development = 51 answerable + 108 unanswerable. Each cohort judged file holds 1,441 rows; two runs make 2,882 cohort replies. Run 0 assembly: 565 rows from the first sealed attempt + 876 from AMENDMENT-1. Reply kinds in run 0: 5 clean code + 441 code with text + 24 several codes + 971 no code = 1,441; judge calls 995 = 24 + 971; 1 judge parse fallback. 147 of 956 (run 0) and 152 of 956 (run 1) are right codes; the pooled primary averages both. Refusals with one of the 7 released codes (AMENDMENT-4's R): 536 (run 0) and 530 (run 1), 1,066 pooled; with invalid labels counted as refusals (the any-code outcome) 570 and 568, 1,138 pooled; the difference, 34 + 38 = 72, is the invalid labels. Llama: 684 refusals with a released code under the first judge, 652 under the second. 121 (run 0) and 123 (run 1) of 485 answerable items got a refusal label under the AMENDMENT-2 definition; 113 (run 0) and 117 (run 1) under the released definition. Invalid labels: 34 and 38 of the 956 unanswerable rows, 42 and 44 of all 1,441 cohort rows. Missed refusals for OLMo: 386 and 388 of the 956 cohort rows, 434 of all 1,064 in one run. Best constant: 187 of 1,064 (contradictory context) and 170 of 956 (missing information). Cells: 676 for the 956 unanswerable cohort rows, 1,017 for all 1,441 cohort rows, 1,125 for the full 1,600-row release. The rerun subset (136 unanswerable + 64 answerable = 200) is the first 200 cohort ids of run 0. Re-judged replies: 2,121 = 108 development + 995 run 0 + 1,018 run 1 (the replies the first judge decided); by writer 522 + 554 + 522 + 523. Llama run 0: 1,441 replies = 956 unanswerable + 485 answerable; 363 of the 956 judge-decided; 9 invalid first-judge labels on the 956 (947 rows when scored as missing); 728 replies re-labelled by both judges; confusion rows 167 false premise and 164 granularity, as for OLMo.

## Checks on the numbers

- Second implementation of the primary (validate/validate_extension.py, imports nothing from src/ or scripts/): 81 of 81 checks, 10 of 10 planted corruptions rejected; on a second resampling stream (20261211) the decisions are unchanged and no bound moves more than 0.28 points.
- Second implementation of the AMENDMENT-2 base analyses (validate/validate_amend2.py, results/amendment-2-validation.json): 107 of 107 checks, 10 of 10 planted corruptions rejected; on resampling stream 20261212 every decision is unchanged and bounds move at most 0.41 points.
- Clean rerun of the primary (results/rerun.json, matched true): fresh environment from uv.lock; 200 of the 2,882 cohort replies regenerated word for word, and from the original judged files every field of the sealed analysis reproduced exactly. Run 1 and run 0 rows 201 to 1,441 were not regenerated.
- Second implementation of the fidelity verdict (validate/validate_fidelity.py, results/amend-2/fidelity-validation.json): 40 of 40 checks, 8 of 8 planted corruptions rejected; on resampling stream 20261213 every bound is within 1.5 points. Clean rerun (results/fidelity-rerun.json): 83 of 83 fields identical.
- Clean rerun of the AMENDMENT-2 base analysis (results/amendment-2-rerun.json): 599 of 600 fields identical; the one non-match is the permutation expectation for run 0, 0.0889197930708496 against 0.08891979307084959, a 1.4e-17 difference from summing over a Python set whose order follows the string hash seed (results/amendment-2-rerun-disposition.json). No displayed number changes.
- Second implementation of the AMENDMENT-2 after analysis (validate/validate_amend2_after.py, results/amendment-2-after-validation.json): 97 of 97 checks, 9 of 9 planted corruptions rejected; on resampling stream 20261214 every decision is unchanged and bounds move at most 0.28 points. Its first trial crashed on one resample with a NumPy SVD convergence error before writing a record; a pivoted-QR fallback fixed it and was used once. Clean rerun (results/amendment-2-after-rerun.json): 299 of 299 fields identical.
- Fix round 2 recomputations (scripts/fix2_zero_compute.py, results/fix-2/zero-compute.json): second implementation validate/validate_fix2.py, 149 of 149 checks, 10 of 10 planted corruptions rejected (results/fix-2-validation.json); on its own resampling stream 20261215 the joint probability at a true gap of 0 is 55.2% against the reported 54.7%. Clean rerun in a fresh venv (results/fix-2-rerun.json): 477 of 477 fields identical.
- AMENDMENT-3 primary analysis on the real Llama outputs: second implementation validate/validate_amend3.py (results/amendment-3-validation.json), 98 of 98 checks, 7 of 7 planted corruptions rejected; on its own resampling stream 20261216 no verdict or decision differs, the qwen Llama floor interval is -3.4 to 2.2 against the reported -3.3 to 2.1, and the worst contrast bound moves 0.49 points. One pivoted-QR fallback was used.
- AMENDMENT-3 after analysis: second implementation validate/validate_amend3_after.py (results/amendment-3-after-validation.json), 41 of 41 checks, 7 of 7 corruptions rejected. Clean rerun (results/amendment-3-rerun.json): matched, 616 of 616 leaf fields, identical sha256 for both result files.
- AMENDMENT-4 decomposition and constant tables: second implementation validate/validate_amend4.py (results/amendment-4-validation.json), 114 of 114 checks, 10 of 10 planted corruptions rejected (reorder, score change, membership change, consistent label flip, gold flip, edited C, verdict, bound, constant count, missed-refusal count); on its own resampling stream 20261217 the primary rows are 4.9 (-1.1 to 9.5) and 1.8 (-3.7 to 6.1), both "not separable" as reported; the secondary OLMo run 1 second-judge row is 0.0 to 11.2 there (section 3). Clean rerun in a fresh venv rerun/env-fix3/.venv (results/amendment-4-rerun.json): matched, 475 of 475 leaf fields, identical sha256 for both result files.
- AMENDMENT-5 coverage summary: second implementation validate/validate_amend5.py (results/amendment-5-validation.json), 29 of 29 checks, 6 of 6 corruptions rejected; the rebuilt pooled outcome gives the sealed gaps exactly, and its 100 by 400 replication gives 92.0% and 95.0%.
- Claims: findings/check_claims.py re-reads all 609 display values in claims.json (62 claims) from their JSON pointers: 0 problems.

## What failed or changed

- The first tier 1 run stopped in a laptop reboot after 565 run 0 replies; AMENDMENT-1.md resumed it with the same seeds. One row whose reply was lost (index 565) was generated again.
- The first rerun driver's environment build was killed (rc -15); a restarted driver finished it.
- The development-slice baselines were stopped at the time box before the seal, so the slice ran only in fix round 1 under AMENDMENT-2.
- The first AMENDMENT-2 launch failed before doing anything (setsid is absent on macOS); the relaunch finished at 20:10 on 12 Dec with rc 0 and no failed step.
- The development-slice judging ended rc 1 after 94 of 159 rows (part 2); the driver judged the other 65 in part 3, so the judged file is assembled from two parts with no row judged twice.
- H1 was not supported: no simultaneous interval excluded zero. The generator result is inconclusive at this design's resolution, and the within-cell, any-code and false-refusal contrasts are inconclusive.
- AMENDMENT-3: the first start of rerun/rerun_amend3.py stopped before any analysis because its venv path was relative to the tree folder; with an absolute path it ran, the partial tree was removed and no record had been written.
- AMENDMENT-3 did not find a model that beats the constant code: Llama-3.1-8B-Instruct, the protocol's own second family, is not shown to beat 17.8%, so the objection the run was meant to answer is confirmed rather than answered.
- AMENDMENT-4's coverage step (item 3) failed after 335 s with a NumPy "SVD did not converge" error inside one bootstrap, after 250 of 800 data sets; no coverage number was read, the receipt is kept, and AMENDMENT-5 reran the check with a least-squares fallback (used 2 times in 800,800 fits).
- Corrected after review: the earlier "sit at the floor" wording (now "not shown to beat the best constant code", with upper bounds), the "about 1.5 points above the constant code" comparison (now like for like on 1,064 items, 1.7 points), the reading of "no dependence beyond margin" as equivalence, the decision labels on the two Llama intervals that miss zero by 0.6 points, the description of the pattern-only score, the within-cell wording, the "blind" second judge, and the 27.5% against 40.8% population mix. Sealed sentences are corrected in ERRATA.md entries 4 to 6; unsealed ones in place.

## Limits

- Two evaluated checkpoints from two families, neither shown to beat a constant code (OLMo below it under the second judge, upper bounds +0.4 for OLMo pooled and +2.1 for Llama). The generator result says nothing about models above that floor. Llama has one sampling run.
- The decomposition's code-choice comparison is not separable from the best constant for either primary row, and the best constant code is itself chosen on the data (re-chosen inside each resample).
- The adjustment is additive. The within-cell check drops additivity of source and stratum effects but still pools one generator effect across cells; it is inconclusive and admits a 14.0 point gap.
- A judge different from the paper's Claude-4-Sonnet, and 4-bit weights. The first judge decides 995 (run 0) and 1,018 (run 1) of 1,441 OLMo replies; a second judge from another family (kappa 0.78) gives the same pooled label, and no human hand check was done.
- The 10 point margin was set from detectability. Gaps of about 5 points are not ruled out, and at a true gap of 0 all six intervals land inside the margin together only 54.7% of the time. Simulated coverage of the simultaneous intervals is 93.25% and 92.75% against a nominal 95%, under the additive model only.
- Two sampling runs for OLMo; how the result moves with another pair of runs is not estimated.
- Amendments 2 to 5 and the diagnostics were chosen after the primary result. Their intervals are uncorrected for the number of analyses run.
- Only RefusalBench-NQ is tested; RefusalBench-GaRAGe (CC-BY-NC-4.0) is not used.

## Unrun

- The next design, written here and not sealed or run (fix round 3, ruling 5): an above-floor model, Qwen2.5-14B-Instruct in 4-bit MLX, screened first on the 159-row development slice (it must beat the best constant code there before the cohort runs), then at least three sampling runs on the 956 cohort rows, judged as above, with DeepSeek-R1 minus GPT-4o as the single pre-specified contrast (the sign-consistent lead from section 6). It needs more than a day of laptop time and a new amendment sealed before any reply exists. Its first command, once that amendment is sealed and the weights are in the shared cache (the model directory below does not exist yet), from the package folder: (cd ../../toolkit && PRT_HEAVY_GB=12 python3 -m prt heavy -- "$OLDPWD/environment/.venv/bin/python" -m rb.cli generate --model-dir "$OLDPWD/../../cache/models/mlx-community-Qwen2.5-14B-Instruct-4bit" --ids "$OLDPWD/results/dev/dev-ids.txt" --seed 0 --out "$OLDPWD/results/amend-6/qwen14b-s0-dev-replies.jsonl")
- Done after the first write-up: the AMENDMENT-5 coverage simulation was rerun in a fresh venv on 13 Dec and matched on all 56 fields (results/amendment-5-rerun.json).
- A Llama-3.1-8B-Instruct run 1, which would give Llama a two-run average and a like-for-like interaction with the OLMo pooled result: not sealed or launched (run 0 took about 11.5 hours of wall time, generation and both judges).
- Sampling runs 2 and 3 on the 956 rows (1,912 replies, about 5.5 to 13 hours plus judging): not sealed or launched.
- Tier 2 (7B SFT, 1B DPO, 1B SFT; about 20 to 32 h): from the package folder, (cd ../../toolkit && PRT_HEAVY_GB=16 python3 -m prt heavy -- "$OLDPWD/environment/.venv/bin/python" "$OLDPWD/scripts/run_sealed.py" 2)
- The 7B DPO to SFT ratio and the 1B against 7B ordering (need tier 2); a human hand check of the judges; the Claude-4-Sonnet judge (paid API) and the 13B and 32B OLMo checkpoints (outside this laptop).
