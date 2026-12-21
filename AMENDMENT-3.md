# AMENDMENT-3: tier 3, Llama-3.1-8B-Instruct, with a floor check first

Written 2026-12-12, after the sealed primary result, AMENDMENT-2 and a second 10-model review panel had been read. Locally hash-sealed in results/amend-3/freeze.json together with the three scripts below, before any Llama-3.1-8B-Instruct reply existed (the mirror was not yet downloaded). The analysis script was tested only on stand-in files built from OLMo-2-7B-DPO run 1, which were deleted after the test. PROTOCOL.md, AMENDMENT-1.md, AMENDMENT-2.md and every file in the earlier seals are unchanged.

## Why

- OLMo-2-1124-7B-DPO scores 15.6% pooled on the 956 unanswerable cohort items, below the 17.8% a constant REFUSE_INFO_MISSING_IN_CONTEXT reply gets (difference -2.1 points, source-cluster interval -4.7 to 0.4). A generator comparison on a checkpoint at this level says little about models that can do the task.
- PROTOCOL.md already lists tier 3 (Llama-3.1-8B-Instruct run 0 on the cohort) as a second model family. It was never run.
- Risk stated now: in the paper's Figure 1 scatter, Llama3.1-8B sits near OLMo-7B on refusal accuracy (a visual placement, no printed number). Llama may also fail to clear the floor; that outcome is reported as it falls.

Status: secondary analyses chosen after the primary result was known. They do not change the sealed primary endpoint or its decision.

## Change

New run directory results/amend-3/. Driver scripts/amend3_driver.py, started detached. Every model call goes through prt heavy with its own gzip receipt in results/amend-3/receipts/, one model job at a time, on the shared ollama server at 127.0.0.1:11434 (never started, stopped or restarted by this package).

1. Model: mlx-community/Meta-Llama-3.1-8B-Instruct-4bit at 241a666dad6cb93c8ff213d39a7f34a36bf26db4 (the sealed tier 3 pin; ungated mirror, no login), downloaded by the sealed scripts/fetch_models.py --mlx-mirror. If the download fails or asks for a login, the run stops, the failure is kept, and tier 3 is reported as unrun; no other copy of the weights is used.
2. Generation: the sealed entry point rb.cli generate, run seed 0, the sealed prompt and sampling settings, PRT_HEAVY_GB=8, part by part as in AMENDMENT-1 (only ids without a complete reply line are generated, so an interruption resumes without regenerating a finished row; every part keeps its progress JSONL). Phase U first: the 956 unanswerable cohort rows. Phase A after: the 485 answerable cohort rows. Together they are the sealed tier 3 job llama31-8b-s0-cohort, which this replaces; results/sealed/ gets no tier 3 file.
3. Judges: the sealed first judge rb.cli judge (qwen2.5:7b-instruct-q4_K_M, PRT_HEAVY_GB=6), then scripts/rejudge_amend3.py, a copy of the sealed scripts/rejudge_amend2.py with only the output directory changed (gemma2:9b-instruct-q4_K_M on every reply the first judge decided, generator-blind, PRT_HEAVY_GB=8).
4. scripts/analyze_amend3.py primary, run by the driver after phase U, in this order and under both judges:
   - (a) Floor check, read first. Llama's exact-code refusal accuracy on the 956 rows, and Llama minus the always-REFUSE_INFO_MISSING_IN_CONTEXT baseline (17.8%) row by row, with a 95% source-cluster interval (10,000 resamples, resampling stream 0). Verdict: "above the floor" if the interval's lower end is above 0, "below the floor" if its upper end is below 0, otherwise "not separable from the floor". The same check for OLMo-2-7B-DPO run 0 sits beside it.
   - (b) The sealed additive contrast (generator, source and class-by-intensity indicators, least squares, six pairs, source-cluster simultaneous intervals) and the sealed decision rule with the 10-point margin, on Llama run 0; and the within-cell check (source by class by intensity cell effects) from AMENDMENT-2.
   - (c) Model by generator interaction: the same contrast on the row-level difference Llama run 0 minus OLMo-2-7B-DPO run 0, which equals Llama's six gaps minus OLMo's six gaps, resampled jointly by source, with simultaneous intervals. Decision: "model by generator interaction" if any simultaneous interval excludes 0; "no interaction beyond margin" if all six lie inside plus or minus 10 points; otherwise "inconclusive". The same against the OLMo two-run average is secondary.
   - Reading fixed now: if Llama is "above the floor", its generator contrast is reported as the result for an above-floor model. If it is not, the report says both checkpoints fail to clear the 17.8% floor and the generator question stays open above it. Either way every number in (a) to (c) is reported.
   - Also: permutation reference range of Llama's own labels, every constant-code accuracy, the confusion matrix, pattern-only scoring with its contrast, the number of judge-decided replies and the invalid-label count with invalid labels scored as missing.
5. scripts/analyze_amend3.py after, run after phase A: answer accuracy on the 485 answerable rows, FRR and MRR as defined in the released run_models_all.py, refusal accuracy, under both judges, and the two judges' agreement on Llama's replies (label agreement with a source-cluster interval, kappa on correctness).
6. The driver writes results/amend-3/extension-run.json at the end, with any failed step kept. The earlier records are not rewritten.

## Not changed

Question, hypothesis, cohort, generation settings, first judge, the sealed primary endpoint and its decision for OLMo-2-1124-7B-DPO, the 10-point margin and the 10,000 source-cluster resamples. Sampling runs 2 and 3 and tier 2 stay unrun.

## Recomputed before this seal (no model output)

results/fix-2/zero-compute.json, from scripts/fix2_zero_compute.py, uses only files that already existed: cell counts, answer accuracy under the second judge, an invalid-label sensitivity, FRR and MRR for OLMo-2-7B-DPO, and the joint chance that all six intervals land inside the margin. It does not touch any Llama output.

## Cost

PROTOCOL.md estimated about 7 hours for tier 3 generation (an estimate; OLMo-7B in 4 bits measured 10.3 s per reply on this laptop). Judging about 1 hour, second judge about 1 to 2 hours (estimates). Download about 4.5 GB; free disk at the seal 67 GB. Peak model memory about 6 GB.
