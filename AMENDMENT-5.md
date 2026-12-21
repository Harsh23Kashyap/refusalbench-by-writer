# AMENDMENT-5: the coverage check again, with a least-squares fallback

Written 2026-12-13, after AMENDMENT-4 item 3 stopped. Locally hash-sealed in results/amend-5/freeze.json with the two scripts below before the new run started. AMENDMENT-4.md, its scripts, its run directory and the failed step's receipt are unchanged.

## Why

AMENDMENT-4 item 3 (scripts/coverage_amend4.py) exited 1 after 335 seconds: numpy's SVD least-squares solver raised LinAlgError ("SVD did not converge in Linear Least Squares") inside the bootstrap of one simulated data set. The progress file results/amend-4/coverage-progress.jsonl reached 250 of 800 data sets; no coverage.json was written and no coverage number was read. The receipt is results/amend-4/receipts/coverage.json.gz. The same solver failure occurred once in the AMENDMENT-3 second implementation, which then used a pivoted-QR solve.

Status: a correction of a failed step in a secondary check chosen after the primary result. It does not change any sealed endpoint or decision.

## Change

New run directory results/amend-5/. scripts/coverage_amend5.py is scripts/coverage_amend4.py with one change: its own copy of the sealed stats.generator_contrast, line for line, whose least-squares fit falls back to scipy.linalg.lstsq with the pivoted-QR driver (gelsy) when numpy raises LinAlgError. The number of fallbacks and the number of fits are reported. Everything else is as AMENDMENT-4 item 3 sealed it: the same two scenarios, 400 simulated data sets each, 1,000 source-cluster resamples each, simulation stream 20261214, 6 workers, prt heavy with PRT_HEAVY_GB=2, 90-minute limit. The same streams mean the first data sets are the ones the failed attempt drew. scripts/amend5_driver.py runs it with a gzip receipt in results/amend-5/receipts/ and writes results/amend-5/extension-run.json. It is started detached because it runs past the stage time box.

## Not changed

Everything in PROTOCOL.md and AMENDMENT-1 to AMENDMENT-4, including AMENDMENT-4 items 1 and 2 and their outputs.

## Cost

About 35 CPU minutes, about 16 minutes wall time on 6 workers (the failed attempt drew 250 data sets in 297 seconds). Peak memory under 2 GB.
