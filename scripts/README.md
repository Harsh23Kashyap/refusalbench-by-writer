# scripts

Run from the package folder with `environment/.venv/bin/python`. Model jobs go through the toolkit's heavy queue.

- fetch_models.py: downloads one checkpoint at a pinned revision, converts it and records hashes in environment/models/.
- run_dev.py: development-slice runs (before the seal).
- run_sealed.py <tier>: sealed runs; checks results/freeze.json first. Tier 1 is done; tiers 2 and 3 are unrun.
- analyze.py: the sealed analysis.
- power_check.py: the power check behind the 10 point margin.
- launch_extension.py: sequenced the first tier 1 attempt.
- resume_amend1.py, analyze_amend1.py: AMENDMENT-1 resume and analysis (results/amend-1/freeze.json). analyze_amend1.py refuses to overwrite results/extension/analysis.json.
- amend2_driver.py, rejudge_amend2.py, analyze_amend2.py: AMENDMENT-2 (results/amend-2/freeze.json). The driver runs the 159-row development slice, its judging, the gemma2 second judge and then `analyze_amend2.py after`; it resumes from the files on disk. `analyze_amend2.py base` needs no new generation and wrote results/amend-2/analysis-base.json.
- fix2_zero_compute.py: fix round 2 recomputations from existing files (cell counts, second-judge answer accuracy, invalid labels, FRR and MRR, joint margin probability). Output results/fix-2/zero-compute.json; no generation.
- amend3_driver.py, rejudge_amend3.py, analyze_amend3.py: AMENDMENT-3 (results/amend-3/freeze.json). The driver downloads the Llama-3.1-8B-Instruct 4-bit mirror, generates the 956 unanswerable then the 485 answerable cohort rows part by part through the heavy queue (PRT_HEAVY_GB=8), judges with qwen2.5 and gemma2 and runs `analyze_amend3.py primary` and `after`; it resumes from the progress files on disk. It ran from 12 Dec 23:15 to 13 Dec 10:55 IST, rc 0 (results/amend-3/extension-run.json); do not start it again.
- amend4_driver.py, analyze_amend4.py, fix3_zero_compute.py, coverage_amend4.py: AMENDMENT-4 (results/amend-4/freeze.json), CPU only, no model call. analyze_amend4.py writes results/amend-4/decomposition.json (refusal rate times code accuracy given a refusal, each against a matched constant); fix3_zero_compute.py writes results/amend-4/zero-compute.json (every constant code on 1,064 and 956 rows, the population fixes). coverage_amend4.py failed on a numpy SVD error (exit 1, kept). The driver ran on 13 Dec 13:59 to 14:04 IST; do not start it again.
- amend5_driver.py, coverage_amend5.py: AMENDMENT-5 (results/amend-5/freeze.json), the coverage simulation again with a least-squares fallback (2 uses); results/amend-5/coverage.json, 13 Dec 14:07 to 14:24 IST, exit 0.
