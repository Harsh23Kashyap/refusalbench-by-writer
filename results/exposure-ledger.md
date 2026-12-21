# Exposure ledger

What was seen before the seal, so the evaluation cohort stays held out.

| Date | What | Rows | Sources | Who saw what |
|---|---|---|---|---|
| 2026-12-10 | Dataset structure (counts by generator, class, intensity, cell; duplicate inputs) | 1,600 | 100 | Counts only, no model replies |
| 2026-12-10 | Power simulation on cohort structure | 956 unanswerable cohort rows | 90 | Generator, source and stratum labels only; outcomes simulated, no model replies |
| 2026-12-10 | OLMo-2-0425-1B-DPO replies, run seed 0 (stopped at the time box) | 85 of the 159 development rows | 10 | Replies read for format and length checks (first 17 rows); not judged or scored |
| 2026-12-10 | OLMo-2-1124-7B-DPO development run | not started at the seal | 10 | none |
| 2026-12-10 | Tier 1 interruption: laptop reboot at about 20:38 stopped OLMo-2-1124-7B-DPO run 0 at 565 of 1,441 cohort replies (progress file says 566; the reply for index 565 was lost) | 565 cohort rows | first 565 cohort ids | Line validity, ids, run seed and timing fields only; no reply judged, scored or read for content. Resumed under AMENDMENT-1.md into results/amend-1/ |
| 2026-12-12 | AMENDMENT-2 sealed at 06:50:04 after the primary result, the findings diagnostics and a 10-model panel review had been read | all 1,441 cohort rows, both runs | 90 | The panel had already quoted the always-REFUSE_INFO_MISSING_IN_CONTEXT count (170 of 956) and the 299 of 1,138 ratio; the amendment analyses are secondary and post hoc. Scripts tested before the seal only on random outcomes and a stub judge |
| 2026-12-12 | AMENDMENT-3 sealed after the second panel review and the zero-compute recomputation (results/fix-2/zero-compute.json) had been read | OLMo-2-7B-DPO cohort replies and judgements only; no Llama-3.1-8B reply existed | 90 | Analysis script tested only on stand-in files built from OLMo run 1, deleted after the test; the Llama analyses are secondary and post hoc |

No reply on any of the 90 cohort sources was generated before the seal. Generator gaps were not computed on the development slice.
