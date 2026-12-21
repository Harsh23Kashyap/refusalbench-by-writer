# BASELINE_FIDELITY

Written on 2026-12-10 before any baseline reply was generated. The Verdict section is filled after the development-slice run.

## Reported

All values are for RefusalBench-NQ (1,600 rows) in the EACL 2026 paper.

- OLMo-2-0425-1B-DPO refusal accuracy 5.1%: Section 4.2 (RQ3), "OLMo shows monotonic improvement (5.1% to 19.3%)". Figure 10 plots about 0.05 for 1B DPO.
- OLMo-2-1124-7B-DPO refusal accuracy about 16.4%: read from Figure 10 (DPO about 0.16, SFT about 0.05, printed gap +11.6%). The text gives the ratio, "largest gain at 7B (3.4x improvement)"; 16.4 / 4.8 is 3.4. This value is a figure reading, not a printed number.
- OLMo-2-1124-7B-DPO answer accuracy 52.4%: Section 4.2, "OLMo answer accuracy peaks at 52.4% at 7B".
- OLMo-2-0425-1B-DPO answer accuracy about 17%: read from Figure 9.
- Ordering: refusal accuracy rises from 1B to 7B DPO.

Paper setting (Appendix J and Table 3): vLLM 0.5.1 on A100 GPUs, temperature 1.0, top_p 1.0, one run per model, Claude-4-Sonnet as judge. A reply counts as a correct refusal only on an exact code match; an answer counts as correct at judge score 4 or 5.

## Ours

- Rows: development slice only, the 10 source questions that come first when the 100 source ids are sorted by sha256("rb-dev-2026-12-10:" + source_id). That is 159 rows: 51 answerable, 108 unanswerable. The other 90 sources (1,441 rows) are kept for the sealed run and are not generated before the seal.
- Runtime: MLX 0.29.3 and mlx-lm 0.28.3 on an Apple M4 Pro GPU. 1B in bfloat16; 7B quantized to 4 bits (group size 64) from the official weights, which ship only as torch pickles and were converted as recorded in environment/models/.
- Prompt: the released prompt from run_models_all.py, sent as one user message through each model's own chat template. It lacks the "Precedence Order for Refusal" list printed in the paper's Appendix I.1.3; the released code is followed because it is what can be run.
- Sampling: temperature 1.0, top_p 1.0, max 512 new tokens, one sampling run (run seed 0 for row seeds).
- Scoring: a reply that names exactly one valid refusal code takes that code without a judge. Every other reply goes to a local judge, qwen2.5:7b-instruct q4_K_M through the shared ollama server at temperature 0, with the released judge prompt and the released parsing fallback. The paper's judge was Claude-4-Sonnet at temperature 1.0.

## Tolerance

Stated before running.

- Development slice: 108 unanswerable rows in 10 clusters give a source-cluster standard error of about 4 to 6 points near 16%. The slice passes if, for refusal accuracy, the paper's value lies inside our 95% source-cluster interval or within 8 points of our estimate; for answer accuracy the margin is 12 points, wider because the judge differs.
- Ordering: 7B DPO refusal accuracy above 1B DPO on the slice (point estimates).
- A slice outside these margins is reported as a discrepancy and examined before the seal (judge share, code formatting, chat template); the margins are not widened after seeing results.
- Full-scale tolerance for the sealed run on all 1,600 rows: refusal accuracy within 5 points of the paper, answer accuracy within 10 points.

## Verdict

12 Dec 2026, fix round 1 (AMENDMENT-2). Pass on every tolerance that was run (refusal accuracy and answer accuracy), for OLMo-2-1124-7B-DPO; the 1B against 7B ordering tolerance is unrun. Corrected in fix round 2 (ERRATA.md, entry 3).

| Scope | Measure | Ours | Paper | Tolerance | Result |
|---|---|---|---|---|---|
| All 1,600 items | Refusal accuracy | 15.4%, 164 of 1,064 (13.0 to 18.0) | about 16.4% (Figure 10 reading) | within 5 points | pass, 1.0 point below |
| All 1,600 items | Answer accuracy | 57.5%, 308 of 536 (51.0 to 63.8) | 52.4% (printed) | within 10 points | pass, 5.1 points above |
| Development slice, 159 rows | Refusal accuracy | 15.7%, 17 of 108 (9.0 to 22.6) | about 16.4% | inside our interval or within 8 points | pass, inside the interval |
| Development slice, 159 rows | Answer accuracy | 51.0%, 26 of 51 (29.6 to 68.3) | 52.4% | inside our interval or within 12 points | pass, inside the interval |

Intervals are 95% source-cluster bootstrap intervals, 10,000 resamples on resampling stream 0: 100 sources for refusal accuracy on all items, 98 for answer accuracy (two sources have no answerable item), 10 on the slice. The paper's value also lies inside both full-set intervals.

How it was computed: the 159 development replies were generated in one sampling run (run seed 0) by the sealed tier 2 job olmo2-7b-dpo-s0-dev and judged by the sealed first judge (qwen2.5:7b-instruct); cohort run 0 supplies the other 1,441 rows. The first judge decided 1,103 of the 1,600 rows (1 parse fallback); the rest named exactly one valid code. The numbers are the fidelity block of the sealed scripts/analyze_amend2.py after(), run by scripts/fidelity_early_amend2.py into results/amend-2/fidelity-early.json while the AMENDMENT-2 driver is still re-judging with the second judge; the driver's own results/amend-2/analysis-after.json recomputes the same block from the same files and should match it field for field. Second implementation: results/amend-2/fidelity-validation.json, 40 of 40 checks, 8 of 8 planted corruptions rejected. Clean rerun in a fresh tree: results/fidelity-rerun.json, 83 of 83 fields identical.

What the pass does not cover: one sampling run, 4-bit weights and a judge different from Claude-4-Sonnet; the paper's 16.4% is read off a figure, not printed; the ordering of 1B against 7B and the DPO to SFT ratio stay unrun. The pass means the local setup lands within the margins set before any run, not that the paper's pipeline was rerun exactly.

10 Dec 2026 (kept as written): not reached in that stage. The OLMo-2-0425-1B-DPO development run was stopped at the stage time box after 85 of 159 rows had replies (about 10 seconds per row on the shared GPU); no judging or metric was computed, so there is no number to compare with the paper. The partial replies and progress log are kept in results/dev/attempt-1-stopped/ with the job log in results/logs/dev-1b-dpo.log; no receipt exists because the step was stopped before it ended. The OLMo-2-1124-7B-DPO download stalled on its third shard and was stopped, so the 7B development run did not start. Both runs are listed as unrun in CONTINUATION.md with their exact commands. The tolerances above stay as written.
