# AMENDMENT-4: refusal rate times code accuracy given a refusal, and a coverage check

Written 2026-12-13, after the sealed primary result, AMENDMENT-1 to AMENDMENT-3 and a third 10-model review panel had been read. Locally hash-sealed in results/amend-4/freeze.json together with the four scripts below, before any interval in this amendment was computed. No model call: every input is a judged file that already exists. The scripts were smoke-tested once on the real judged files at 20 resamples (4 simulated data sets at 20 resamples for the coverage script) into a temporary directory; that output was checked only for exit code, key names and the A = R x C identity, then deleted. PROTOCOL.md, AMENDMENT-1.md, AMENDMENT-2.md, AMENDMENT-3.md and every file in the earlier seals are unchanged.

## Why

- Exact-code refusal accuracy (A) mixes two things: how often a model refuses on an unanswerable item (R) and whether the code it names is right when it does (C). A = R x C exactly, because a reply can only be right on an unanswerable item if it names a refusal code.
- The floor comparison in AMENDMENT-2 and AMENDMENT-3 sets A against always naming REFUSE_INFO_MISSING_IN_CONTEXT, a policy that refuses on every item (R = 1) and also refuses every answerable item. A model that refuses less often is held to a policy with a 100% false refusal rate.
- The panel's point figures (OLMo-2-7B-DPO run 0: C = 147 of 536 refusals, 27.4%, against 22.6% for the best constant code on the same refused rows) suggest that the codes OLMo names carry signal once it refuses, while its low refusal rate keeps A under the floor. Those point figures were known before this seal; no interval was.

Status: secondary analyses chosen after the primary result and three review panels were known. They do not change the sealed primary endpoint or its decision.

## Change

New run directory results/amend-4/. Driver scripts/amend4_driver.py runs the three steps below, each with its own gzip receipt in results/amend-4/receipts/ and a line in results/amend-4/launcher.jsonl, and writes results/amend-4/extension-run.json at the end. A failed step is kept and reported.

1. scripts/analyze_amend4.py, on the 956 unanswerable cohort rows, for OLMo-2-7B-DPO run 0, run 1 and both runs pooled, and Llama-3.1-8B-Instruct run 0, each under the first judge (qwen2.5:7b-instruct-q4_K_M) and the second-judge merge (gemma2:9b-instruct-q4_K_M where it judged the reply, else the first judge's pattern decision):
   - refused: the predicted type is one of the 7 released refusal codes. R = share refused; C = correct / refused; A = R x C (checked to 1e-12).
   - Matched constants: always refuse (R = 1) for R; for C, the best constant code on the same refused rows (K_best, the largest share of refused rows whose gold label is one code, re-chosen inside every resample so the interval carries the choice) and always REFUSE_INFO_MISSING_IN_CONTEXT on the refused rows (K_info, a fixed code). Also A minus R x K_best: the model against a policy that refuses on the same rows and always names the best constant code there.
   - Intervals: 95% percentile, 10,000 source-cluster resamples, resampling stream 0; pooled runs resample sources, so both runs of a source move together. The row-bootstrap SE of C (resampling stream 0) is reported beside the cluster SE.
   - Primary for this amendment: C minus K_best for OLMo-2-7B-DPO run 0 and for Llama-3.1-8B-Instruct run 0 under the first judge. Verdict per checkpoint: "codes beat the best constant on the refused rows" if the interval's lower end is above 0, "codes below the best constant on the refused rows" if its upper end is below 0, otherwise "not separable". The other six rows are secondary and descriptive, each with its own interval; no correction across the two primary rows or the secondary rows.
   - Reading fixed now: if a checkpoint's codes beat K_best, the report says its refusals pick codes better than any constant code but it refuses too rarely to beat the always-refuse floor on A. If not, the report says neither the rate nor the code choice is shown to beat its matched constant. Either way every number is reported.
2. scripts/fix3_zero_compute.py (fix round 3, ruling 2; no interval): the accuracy of each of the 7 constant codes on all 1,064 unanswerable items and on the 956 cohort items; the paper's OLMo-2 DPO endpoints 5.1% and 19.3% against the best constant and the uniform 1/7 code on both populations; the missed-refusal rate on the 956 cohort rows for every checkpoint, run and judge; the invalid-as-missing scores beside the best constant recomputed on the same reduced rows.
3. scripts/coverage_amend4.py (fix round 3, ruling 4), run inside prt heavy with PRT_HEAVY_GB=2 (expected under 1 hour of CPU; 6 worker processes): coverage of the sealed simultaneous intervals for the pooled OLMo contrast by parametric simulation. Outcomes are redrawn as the mean of two Bernoulli draws per row from the fitted additive model clipped to [0.005, 0.995], once with generator effects set to 0 and once at the sealed estimates; 400 simulated data sets per scenario, 1,000 source-cluster resamples each, simulation stream 20261214. Reported: the share of data sets whose six simultaneous intervals all cover the true gaps (nominal 95%, with its Monte Carlo SE), per-pair coverage, and under the null the share the sealed rule calls "generator dependence". Limit stated now: rows are independent given the fitted model, so this checks the interval procedure under the additive model, not under within-source correlation beyond the source effects. If the step fails or times out (90 minutes), it is reported as unrun with its command.

## Not changed

Question, hypothesis, cohort, generation settings, both judges, the sealed primary endpoint and its decision for OLMo-2-1124-7B-DPO, the 10-point margin, the AMENDMENT-3 floor verdicts and the 10,000 source-cluster resamples. No row is regenerated or re-judged.

## Cost

No model call. Steps 1 and 2 take seconds to minutes. Step 3: about 800 x 1,000 least-squares fits at about 2.6 ms each, about 35 CPU minutes (an estimate from a timing on this laptop), about 6 to 10 minutes wall time on 6 workers. Peak memory under 2 GB.
