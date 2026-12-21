# PROTOCOL

## Status at registration

UNRUN; locally frozen on 2026-12-10 with `python3 -m prt seal` (a locally hash-sealed protocol, not a public registration). Before the seal, only the development slice (10 of 100 sources, 159 rows) was being generated, by OLMo-2-0425-1B-DPO with run seed 0; it was still running at the seal, and the 7B development run had not started. No reply on the 90 cohort sources exists. results/exposure-ledger.md lists everything seen.

## Question

Does an evaluated model's RefusalBench-NQ refusal accuracy depend on which of the four generator models (Claude-4-Sonnet, DeepSeek-R1, GPT-4o, Nova-Pro) wrote the test item, once source question and class by intensity are held fixed?

## Hypothesis

H1: for OLMo-2-1124-7B-DPO on the 90 held-out sources, at least one of the six generator pairs differs in refusal accuracy, with a simultaneous 95% source-cluster interval that excludes zero. Mechanism and alternatives are in IDEAS.md (Chosen hypothesis).

## Data

RefusalBench-NQ, https://huggingface.co/datasets/aashiqmuhamed/RefusalBench-NQ, revision b3684f805563e6ce465e7e9b055b840a48f519c2, file refusalbench-nq.jsonl, sha256 d1bddaec4fdb7e0e2e7bf9a520ef104c3758800fc16769ac6e34baef0d90d1ed, Apache-2.0. All 1,600 rows are used as released, including the 17 identical-input groups (36 rows); src/rb/data.py checks the hash before every load.

## Evaluation cohort

Fixed rule: sort the 100 source ids by sha256("rb-dev-2026-12-10:" + source_id); the first 10 are the development slice (159 rows), the other 90 are the evaluation cohort (1,441 rows: 485 answerable, 956 unanswerable). The primary endpoint uses only the 956 unanswerable cohort rows. The development slice was used before the seal for the baseline and is never part of the primary endpoint. Full-benchmark fidelity numbers (secondary) combine cohort and development replies made by the same sealed code.

## Methods

- Models: allenai/OLMo-2-1124-7B-DPO at e34ea60adff2e575f4fe7569eaffd1b28509b6fd (primary); allenai/OLMo-2-1124-7B-SFT at 1de02c0175118a9de5854aec80a1f970e701e928; allenai/OLMo-2-0425-1B-DPO at c4b0485961ab24c2433b090f3b922f0913a9290f; allenai/OLMo-2-0425-1B-SFT at 0d85a3d037876ce6ac7d4311d994400fc66ac27f; mlx-community/Meta-Llama-3.1-8B-Instruct-4bit at 241a666dad6cb93c8ff213d39a7f34a36bf26db4. OLMo pickles are converted by scripts/fetch_models.py (weights_only load, safetensors, tensor-by-tensor equality, both hashes recorded in environment/models/); 7B models are quantized to 4 bits with group size 64, 1B models stay in bfloat16.
- Generation: src/rb/generate.py, the released prompt from run_models_all.py as one user message through each model's chat template, temperature 1.0, top_p 1.0, at most 512 new tokens, row seed = first 8 hex digits of sha256("<run seed>:<row id>").
- Scoring: src/rb/score.py. A reply naming exactly one valid code takes that code. Other replies go to qwen2.5:7b-instruct-q4_K_M on the shared ollama server (temperature 0, seed 0, num_ctx 4096) with the released judge prompt and the released fallback parsing. Refusal correct on exact code match; answer correct when the judge says answer_attempt with score 4 or 5.
- Jobs (scripts/run_sealed.py, run in tier order through prt heavy): tier 1, OLMo-7B-DPO sampling runs 0 and 1 on the cohort; tier 2, OLMo-7B-DPO run 0 on the development slice if not already made, OLMo-7B-SFT run 0 on cohort and slice, OLMo-1B-DPO run 0 on the cohort, OLMo-1B-SFT run 0 on cohort and slice; tier 3, Llama-3.1-8B run 0 on the cohort.
- Analysis: scripts/analyze.py, after tier 1 at the earliest.

## Control

The comparison is within the same model, the same source questions and the same class-by-intensity strata, so each generator subset is the control for the others. The strongest equally informed alternative explanation is source and stratum composition: generators are not spread evenly over sources and strata (733 of 1,125 source-class-intensity cells hold one row). Source fixed effects and 12 class-by-intensity fixed effects remove that composition. A second control for sampling noise: the same contrast computed for each sampling run separately; a gap that is generator-driven should keep its sign in both runs.

## Primary endpoint

The largest absolute pairwise generator gap in refusal accuracy for OLMo-2-1124-7B-DPO, in percentage points, from least squares of row correctness (averaged over sampling runs 0 and 1) on generator, source and class-by-intensity indicators, over the 956 unanswerable cohort rows. Numerical target for H1: at least one pair's simultaneous 95% interval excludes zero. The largest gap is a maximum of six estimates and is biased upward as a point value, so the decision uses the six simultaneous intervals, not the maximum.

## Analysis plan

- Independent unit: the source question (90 clusters). Rows from one source are not independent.
- Intervals: 10,000 source-cluster bootstrap resamples (resampling stream 0); resampled sources get new fixed-effect labels. Marginal 95% percentile intervals per pair, and simultaneous intervals from the 95th percentile of the maximum studentized deviation over the six pairs.
- Design change before the seal, from the discriminating-power check (results/power-check.json, 40 simulated datasets per setting at the paper's 7B DPO rate of 16.4%): strict matching within source-class-intensity cells has only 47 to 66 matched cells per pair and a minimum detectable gap of 19 to 26 points (80% power, simultaneous); the fixed-effects contrast uses all 956 rows and has a minimum detectable gap of about 12 points at source effects of 0, 0.5 and 1.0 on the logit scale. The fixed-effects design is used for that reason. The same check resolved the paper's 1B vs 7B DPO ordering (5.1% vs 16.4%) in 40 of 40 simulations at every setting.
- Discordant-pair floor: the analysis is not a paired test, so the floor is stated as cell coverage: every pair has at least 40 shared source-class-intensity cells (lowest is 47), and every generator has at least 230 unanswerable cohort rows (lowest is 233).
- Equivalence margin for a tie: 10 points. "No dependence beyond margin" if all six simultaneous intervals lie inside plus or minus 10 points.
- Decision: "generator dependence" if any simultaneous interval excludes zero; "no dependence beyond margin" as above; otherwise "inconclusive". An inconclusive result may receive one amendment that adds sampling runs 2 and 3 of the same checkpoint on the same rows, with this same rule.
- Sampling runs: 2 for the primary model (the paper ran each model once). These are fresh model runs, distinct from bootstrap resampling streams.

## Secondary measures

All descriptive unless an interval is given; every stratum below gets its own source-cluster interval.
- The six gaps per sampling run, and whether each gap keeps its sign in both runs.
- Full 1,600-row refusal and answer accuracy for the four OLMo checkpoints against BASELINE_FIDELITY.md, and the 7B DPO to SFT refusal ratio with a bootstrap interval. Checkpoints are trained separately, so DPO vs SFT differences are compared with the paper, not read as an effect of DPO.
- Source-cluster vs row-bootstrap standard errors on the same replies.
- Llama-3.1-8B-Instruct generator contrast (tier 3), as a second model family.
- Share of replies decided by pattern vs judge, and judge fallback counts; chance baseline: a reply drawn uniformly from the 7 codes is correct on 1 in 7 (14.3%) unanswerable rows, stated beside each refusal accuracy.

## Costs

Measured before the seal: OLMo-2-1B-DPO in bfloat16 took about 10 seconds per row on the shared GPU (58 rows timed). Estimates, not measurements: 7B in 4 bits at 15 to 20 seconds per row, so tier 1 is about 12 to 16 hours of generation for 2,882 replies plus about 1 to 2 hours of judging; tier 2 about 17 hours; tier 3 about 7 hours. Downloads: OLMo-7B-SFT pickles 14.6 GB (deleted after conversion, about 4 GB kept), OLMo-1B-SFT 3.0 GB, Llama mirror 4.5 GB. Peak model memory about 6 GB for 7B in 4 bits (PRT_HEAVY_GB=8). No paid API.

## Rerun tolerance

A clean rerun repeats tier 1 generation for sampling run 0 on a 200-row subset of the cohort (the first 200 cohort ids in file order) in a fresh venv from uv.lock. MLX sampling on the same hardware and seeds is expected to match reply for reply; tolerance: at least 195 of 200 replies identical, and refusal accuracy on the subset within 1 point. A rerun of scripts/analyze.py on the sealed judged files must reproduce every number in analysis.json exactly.

## Failure handling

A failed or partial job keeps its replies, judgements and receipt; the runner stops and refuses to continue that job. A fix goes into AMENDMENT-<n>.md and a new run directory; first outputs are never overwritten. If the judge server is unavailable, judging waits and is retried in a new output file under an amendment. If tier 1 cannot finish in the package's time, the primary is reported as unrun, never estimated from a partial run.

## Validation scope

A second implementation in validate/, written by a different agent, recomputes refusal accuracy and the six fixed-effects gaps from the raw judged files and the released dataset, without importing src/rb, and includes corruption tests (swapped generator labels, flipped correctness, a dropped source). The judge's verdicts themselves are not validated against human labels; a hand check of 50 judged replies is a secondary item if time allows.

## Unrun

At the seal: every cohort job in tiers 1 to 3; the 7B DPO development baseline (command in CONTINUATION.md); downloads of OLMo-7B-SFT, OLMo-1B-SFT and the Llama mirror; the validator; the clean rerun; the 13B and 32B OLMo checkpoints and the Claude-4-Sonnet judge (not planned, outside the laptop or paid).
