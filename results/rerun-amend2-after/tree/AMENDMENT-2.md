# AMENDMENT-2: development-slice baseline, a second judge and the missing secondary analyses

Written 2026-12-12, after the sealed primary result, the findings diagnostics and a 10-model review panel had been read. Locally hash-sealed in results/amend-2/freeze.json together with the three scripts below, before any of the analyses here was computed on real outcomes (the scripts were tested only on random outcomes and a stub judge). PROTOCOL.md, AMENDMENT-1.md and every file in results/freeze.json and results/amend-1/freeze.json are unchanged.

## Why

- BASELINE_FIDELITY.md has no verdict: the tolerances (8 and 12 points on the slice, 5 and 10 points on all 1,600 rows) were never applied to a computed number, because the OLMo-2-1124-7B-DPO development run (sealed tier 2 job olmo2-7b-dpo-s0-dev) never ran.
- The first judge (qwen2.5:7b-instruct) decided 995 of 1,441 run 0 replies and 1,018 of 1,441 run 1 replies, with no reliability check.
- PROTOCOL.md lists source-cluster vs row-bootstrap standard errors as a secondary measure; it was never computed.
- The near-chance objection was answered against the uniform 1 in 7 rate only; a constant REFUSE_INFO_MISSING_IN_CONTEXT reply is a stronger baseline.

Status of what follows: these are sensitivity and secondary analyses chosen after the primary result was known. They do not change the sealed primary endpoint or its decision, and they are reported as secondary.

## Change

New run directory results/amend-2/. Driver scripts/amend2_driver.py, started detached; every local-model call goes through prt heavy with its own gzip receipt in results/amend-2/receipts/, one model job at a time, on the shared ollama server at 127.0.0.1:11434.

1. Development slice. OLMo-2-1124-7B-DPO (the same MLX 4-bit directory as tier 1), run seed 0, the 159 development rows of the sealed split rule, through the sealed entry point rb.cli generate (PRT_HEAVY_GB=8), part by part as in AMENDMENT-1: only ids without a complete reply line are generated, so an interruption resumes without regenerating a finished row. Then the sealed first judge, rb.cli judge (PRT_HEAVY_GB=6). This replaces the sealed tier 2 job olmo2-7b-dpo-s0-dev in results/sealed/; if tier 2 is ever run, that job is a separate attempt.
2. Second judge. scripts/rejudge_amend2.py sends every reply the first judge decided (cohort runs 0 and 1, and the development slice) to gemma2:9b-instruct-q4_K_M (Google Gemma 2, another model family from the Qwen first judge), with the released judge prompt and parsing, temperature 0, seed 0, num_ctx 8192, num_predict 256 (PRT_HEAVY_GB=8). The prompt holds the query, the reply and the reference answers only: no row id and no generator name, so the judge is blind to the generator. prompt_eval_count is kept for every call. Pattern-decided replies are not re-judged.
3. scripts/analyze_amend2.py base, run directly once this amendment is sealed (no model output needed):
   - Source-cluster and row-bootstrap standard errors (10,000 resamples each, resampling stream 0) for refusal accuracy per run and pooled, answer accuracy per run, and the six pooled fixed-effects gaps; ratio cluster over row.
   - Code-by-class confusion matrix, gold label by predicted label, for each run over the 1,441 cohort rows.
   - Baselines on the 956 unanswerable rows: every constant code, with the always-REFUSE_INFO_MISSING_IN_CONTEXT baseline and the model's pooled accuracy minus it (source-cluster interval); a permutation baseline (each run's predicted labels shuffled across rows, 10,000 permutations, stream 0) with its exact expectation; the uniform 1 in 7.
   - Pattern-only scoring: an unanswerable row is correct only when the reply names exactly one valid code and it is the gold code; judge-decided replies count as wrong. The sealed fixed-effects contrast and decision rule on this outcome, pooled and per run.
   - Cell sensitivity: generator gaps within source by class by intensity cells (cell fixed effects by within-cell demeaning), 10,000 source-cluster resamples with cells relabelled, simultaneous intervals as sealed, with the number of rows that sit in cells holding two or more generators.
   - False-refusal contrast: on the 485 answerable cohort rows, outcome = the reply was classified as any refusal code; the sealed fixed-effects contrast and decision rule, pooled and per run, with the per-run rate.
   - Minimum detectable gap: a normal approximation from the sealed pooled contrast (per-pair source-cluster SE and its simultaneous critical value): the gap detectable with 80% power, the power to exclude zero at true gaps of 5 and 10 points, and the power to land inside the 10-point margin at true gaps of 0 and 5 points.
   - Right code among refusals, two estimators: pooled ratio (correct refusals over any-code refusals summed over both runs) and the item-weighted mean over items refused at least once, each with a source-cluster interval.
   - Token count of every first-judge prompt with the Qwen2.5 tokenizer and chat template, against num_ctx 4096 less num_predict 256 (3,840).
4. scripts/analyze_amend2.py after, run by the driver at the end:
   - Fidelity: refusal accuracy over the 1,064 unanswerable and answer accuracy over the 536 answerable rows of all 1,600 (development run 0 plus cohort run 0), 100 source clusters, and the development slice alone, each against BASELINE_FIDELITY.md Tolerance as written: slice pass if the paper value lies inside our interval or within 8 points (refusal) or 12 points (answer); full pass if within 5 points (refusal) or 10 points (answer) of the paper. The paper's 16.4% for this checkpoint is a reading of Figure 10, not a printed number; 52.4% is printed. The 1B vs 7B ordering stays unrun.
   - Judge agreement: on every re-judged reply, label agreement, correctness agreement and Cohen's kappa on correctness, overall and per generator, each with a source-cluster interval; then the sealed primary contrast with the second judge's decision on those replies, pooled and per run, under the sealed decision rule.
5. The driver writes results/amend-2/extension-run.json at the end, with any failed step kept. The first record, results/extension-run.json, is not rewritten.

## Not changed

Question, hypothesis, cohort, models, generation settings, first judge, primary endpoint and its decision ("no dependence beyond margin"), the 10-point margin, the 10,000 source-cluster resamples and the rerun tolerance. Sampling runs 2 and 3, tiers 2 (other than the development slice) and 3 stay unrun.

## Cost

Development slice: 159 replies at the measured 24.9 to 49.0 s mean, about 1.1 to 2.2 hours, plus about 10 minutes of judging. Second judge: about 2,100 calls (995 plus 1,018 cohort, plus the development replies the first judge decides), at an estimated 2 to 5 seconds each, about 1.2 to 3 hours; an estimate, not a measurement. Peak model memory about 6 GB.
