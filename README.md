# RefusalBench-NQ: a measurement audit of refusal accuracy, and the LLM that wrote each item

[Open the website](https://harsh-refusalbench-measurement.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/refusalbench-by-writer)

[Saved reply-routing check](SAVED_REPLY_ROUTING.md)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

An independent local study of RefusalBench (Muhamed, Ribeiro, Dreyer, Smith and Diab, "RefusalBench: Generative Evaluation of Selective Refusal in Grounded Language Models", EACL 2026, arXiv:2510.10390). RefusalBench-NQ holds 1,600 items built from 100 NaturalQuestions sources (1,064 unanswerable, 536 answerable); each of Claude-4-Sonnet, DeepSeek-R1, GPT-4o and Nova-Pro wrote 400 of them. This study set out to ask whether an evaluated model's refusal accuracy changes with the LLM that wrote the item, after an additive adjustment for the source question and the perturbation class by intensity. On two checkpoints not shown to beat a constant code that question stays unanswered, so the note leads with what the audit of the score found.

## Finding

Evaluated models: allenai/OLMo-2-1124-7B-DPO, 4-bit MLX, run locally at temperature 1.0 with the released prompt, two sampling runs; and, under AMENDMENT-3, Llama-3.1-8B-Instruct (mlx-community 4-bit mirror), one sampling run on the cohort. First judge: qwen2.5:7b-instruct through a local ollama server, used only for replies that do not name exactly one refusal code; second judge: gemma2:9b-instruct on the same server. The note is a measurement audit of the benchmark score, in four parts.

1. Reproduction and measurement audit.
   - Reproduction (reduced): on all 1,600 items in one sampling run, refusal accuracy was 15.4% (164 of 1,064; 13.0 to 18.0 over 100 sources), 1.0 point from the about 16.4% read off the paper's Figure 10 (tolerance 5 points), and answer accuracy 57.5% (308 of 536; 51.0 to 63.8) against the printed 52.4% (tolerance 10). These tolerances could not fail informatively: the refusal window (11.4 to 21.4) contains a uniformly random code's 14.3%, the best constant code's 17.8% and Llama's 17.2%, and the answer tolerance passes two judges that sit 8.0 points apart on the same 536 items (57.5% and 49.4%). The 1B against 7B ordering tolerance is unrun.
   - Release notes: the released evaluation prompt lacks the precedence list printed in Appendix I.1.3; one of 17 identical-input groups (36 rows) carries two gold labels; Section 4.2 says DPO helps refusal "across all scales" while Figure 10 labels the 1B DPO minus SFT gap -4.0%.
   - Resampling unit: a source-cluster bootstrap gives a standard error 1.28 times the row bootstrap's for pooled refusal accuracy, and 1.27 (first judge) and 1.31 (second judge) for OLMo's pooled code accuracy given a refusal; Appendix G does not name its resampling unit.
   - Constant codes on all 1,064 unanswerable items: contradictory context 187 (17.6%), false premise 185 (17.4%), missing information, granularity mismatch and nonfactual query 184 each (17.3%), ambiguous query 140 (13.2%); a uniformly random code scores 14.3%. The paper's OLMo-2 DPO range, 5.1% to 19.3% from 1B to 32B, runs from 12.5 points below the best constant to 1.7 points above it. On the 956 cohort items the best constant is missing information, 170 of 956 (17.8%).
2. Lead new result: refusal rate times code accuracy, each against a matched constant (AMENDMENT-4, locally hash-sealed on 13 Dec before any of its intervals was computed). The paper already splits refusal into a Correct Refusal Rate and a Category Accuracy (Appendix D, Figure 6); what this adds is a matched constant for each factor and source-cluster intervals.
   - OLMo-2-7B-DPO run 0, first judge, 956 cohort items: refused on 56.1% (51.8 to 60.2) and named the right code on 147 of 536 refusals, 27.4% (23.2 to 31.5), giving 15.4%. On the same refused rows the best constant code (false premise) is right on 22.6%: OLMo's code choice is 4.9 points above it (-1.1 to 9.5), not separable. Always naming missing information on those rows gets 14.2%, 13.2 points below OLMo (9.5 to 16.9).
   - Llama-3.1-8B-Instruct run 0, first judge: refused on 71.5% (68.3 to 75.0), right code on 164 of 684 refusals, 24.0% (20.7 to 27.3), giving 17.2%. Best constant on its refused rows (false premise) 22.2%: difference 1.8 (-3.7 to 6.1), not separable.
   - Under the sealed reading neither checkpoint's refusal rate nor its code choice is shown to beat its matched constant. The refusal rates sit 43.9 (OLMo) and 28.5 (Llama) points below always refusing, which a constant code needs and which also refuses every answerable item. The best constant code is re-chosen inside every resample and differs from the point choice in 33.0% (OLMo) and 27.0% (Llama) of draws.
   - Secondary rows, each with its own uncorrected interval and no decision label: OLMo two runs pooled, first judge, 4.9 (-0.7 to 9.3); second judge, OLMo run 1 6.9 (0.2 to 11.3) and pooled 6.4 (0.3 to 10.0), while the second implementation's own resampling stream puts run 1 at 0.0 to 11.2; Llama, second judge, 1.1 (-4.2 to 5.0).
3. The floor, with upper bounds. Neither checkpoint is shown to beat always naming missing information (17.8% on the 956 cohort items) under either judge. OLMo's two runs pooled score 15.6%, -2.1 points (-4.7 to 0.4); OLMo run 0 is -2.4 (-5.2 to 0.4) under the first judge and -2.8 (-5.6 to -0.1) under the second, below the constant; Llama is 17.2% (14.6 to 19.8), -0.6 (-3.3 to 2.1) under the first judge and -1.5 (-4.1 to 1.2) under the second. The upper bounds still allow small advantages: 0.4 points for OLMo pooled and 2.1 for Llama. On false-premise items OLMo named the missing-information code on 65 of 167 (right code 14) and Llama on 110 of 167 (right code 7). Shuffling OLMo's own labels gives 8.9% (reference range 7.3 to 10.6); the shuffle keeps the label mix, so this is weak evidence of item-level signal, since a constant code would also beat every shuffle. On the same 956 rows OLMo answered instead of refusing on 386 (40.4%) in run 0 and 388 (40.6%) in run 1, against Llama's 263 (27.5%); OLMo's 40.8% elsewhere is over all 1,064 items in one run.
4. The generator question, a conditional, low-resolution null. On the 956 unanswerable items, after an additive adjustment for source question and perturbation class by intensity, OLMo's largest gap between two generators was 2.8 points, bounded by 9.2 (DeepSeek-R1 minus GPT-4o; simultaneous 95% interval -3.6 to 9.2), two sampling runs pooled, 0.8 points inside a 10 point margin that was set from detectability, at a score not shown to beat the constant code. All six intervals land inside the margin together only 54.7% of the time at a true gap of 0, and each run alone is inconclusive, so the result is inconclusive at this design's resolution; H1 (some generator moves the score) was not supported. The within-cell check (517 of 956 rows) still pools one generator effect across cells and is inconclusive, upper bound 14.0. A parametric simulation of the sealed contrast under its additive model (AMENDMENT-5, 400 data sets per scenario) found simultaneous coverage of 93.25% with no generator effect (Monte Carlo SE 1.25) and 92.75% at the estimated effects (SE 1.30), against a nominal 95%, and a 6.75% rate of calling "generator dependence" when there is none. Llama's contrasts are inconclusive; two post-hoc Llama intervals that miss zero by 0.6 points (difference in gaps against OLMo pooled, -9.1, simultaneous -17.6 to -0.6; reply-pattern scoring, -8.1, -15.6 to -0.6) carry no decision label and are a sign-consistent lead for a future sealed test. Whether the generator mix moves the score stays open for models above the floor.

Intervals are 95% source-cluster bootstrap intervals over 90 sources (10,000 resamples) unless stated. Full numbers, counts and their reconciliation: FINDINGS.md, CLAIMS.md and ERRATA.md.

## What was reproduced, extended and built

- Reproduced (reduced, inside the preset tolerances, which could not fail informatively; see Finding 1): on all 1,600 items in one sampling run (the 159-row development slice plus cohort run 0), refusal accuracy for the 7B DPO checkpoint was 15.4% (164 of 1,064; 13.0 to 18.0 over 100 sources), 1.0 point from the about 16.4% read off the paper's Figure 10 (tolerance 5 points), and answer accuracy 57.5% (308 of 536; 51.0 to 63.8), 5.1 points from the printed 52.4% (tolerance 10). Both tolerances were locked in BASELINE_FIDELITY.md before the seal. 4-bit weights and a local judge, not Claude-4-Sonnet; no model outputs were released, so no exact re-scoring was possible.
- Extended: the generator contrast above, with a locally hash-sealed protocol (PROTOCOL.md), one resume amendment after a laptop reboot (AMENDMENT-1.md; the endpoint did not change) AMENDMENT-2.md (secondary analyses chosen after the primary result: baselines, confusion matrix, pattern-only scoring, within-cell and false-refusal contrasts, minimum detectable gap, cluster vs row standard errors, and a second judge from another family, gemma2:9b-instruct, which finished on 12 Dec) AMENDMENT-3.md (fix round 2: cell counts, second-judge answer accuracy, invalid-label sensitivity, released-definition false and missed refusal rates, the joint margin probability, all from existing files, and the Llama-3.1-8B-Instruct run 0 with a floor check first, finished 13 Dec 10:55 IST), AMENDMENT-4.md (fix round 3: the matched-constant decomposition, the constant tables on 1,064 and 956 rows and the population fixes, from stored files, no model call; its coverage step failed on a numpy SVD error and is kept as a failed run) and AMENDMENT-5.md (the coverage check again, with a least-squares fallback on that error, used twice).
- Checked: a second implementation (validate/) recomputed every count and all six gaps from the judged files, 81 of 81 checks, and rejected 10 of 10 planted corruptions; for AMENDMENT-2's base analyses, 107 of 107 checks and 10 of 10 corruptions; for the fidelity verdict, 40 of 40 checks and 8 of 8 corruptions, with a clean rerun matching 83 of 83 fields. A clean rerun in a fresh environment regenerated 200 of the 2,882 cohort replies word for word and, from the original judged files, reproduced every sealed analysis field exactly. The AMENDMENT-2 base rerun matched 599 of 600 fields; one shuffled-label expectation differs by 1.4e-17 (summation order) and is reported as a non-match. For the second-judge after analysis, a second implementation passed 97 of 97 checks and rejected 9 of 9 planted corruptions, and a clean rerun in a fresh environment matched all 299 fields. For the fix round 2 recomputations, a second implementation passed 149 of 149 checks and rejected 10 of 10 planted corruptions, and a clean rerun matched 477 of 477 fields. For AMENDMENT-3, second implementations passed 98 of 98 checks (primary analysis) and 41 of 41 (answerable rows), each rejecting 7 of 7 planted corruptions, and a clean rerun in a fresh environment matched 616 of 616 fields. For AMENDMENT-4, a second implementation passed 114 of 114 checks and rejected 10 of 10 planted corruptions, and a clean rerun in a fresh environment matched 475 of 475 leaf fields with identical sha256 for both result files. For the AMENDMENT-5 coverage summary, a second implementation passed 29 of 29 checks and rejected 6 of 6, and its own 100 by 400 replication on another resampling stream gave 92.0% (no effect) and 95.0% (estimated effects); a clean rerun of the coverage simulation itself is unrun.
- Built: a website (website/) that lets a reader compare the four writers' versions of the same item, with every figure taken from claims.json.

## Run it

Apple silicon Mac, Python 3.12, uv, Node 20 or later.

```
cd environment && uv sync --frozen --python 3.12 --group convert && cd ..
environment/.venv/bin/python -m pytest -q tests
python3 findings/check_claims.py
environment/.venv/bin/python validate/validate_extension.py --out "$(mktemp -d)/validation.json"
environment/.venv/bin/python validate/validate_amend2.py --out "$(mktemp -d)/amend2-validation.json"
environment/.venv/bin/python validate/validate_fidelity.py --out "$(mktemp -d)/fidelity-validation.json"
environment/.venv/bin/python validate/validate_amend2_after.py --out "$(mktemp -d)/after-validation.json"
environment/.venv/bin/python validate/validate_fix2.py --out "$(mktemp -d)/fix2-validation.json"
environment/.venv/bin/python validate/validate_amend3.py --out "$(mktemp -d)/amend3-validation.json"
environment/.venv/bin/python validate/validate_amend3_after.py --out "$(mktemp -d)/amend3-after-validation.json"
environment/.venv/bin/python validate/validate_amend4.py --out "$(mktemp -d)/amend4-validation.json"
environment/.venv/bin/python validate/validate_amend5.py --out "$(mktemp -d)/amend5-validation.json"
```

The validators and the runs need the released dataset (environment/README.md gives the URL, revision and sha256; the path is set in src/rb/data.py). Model runs need the checkpoints (scripts/fetch_models.py) and a local ollama server with qwen2.5:7b-instruct-q4_K_M, plus gemma2:9b-instruct-q4_K_M for the second judge. Tier 1 ran from 10 Dec 11:47 to 11 Dec 09:24 IST on this laptop, with a reboot and a resume in between; the AMENDMENT-2 driver (scripts/amend2_driver.py) ran from 12 Dec 06:50 to 20:10 IST; the AMENDMENT-3 driver (scripts/amend3_driver.py) ran from 12 Dec 23:15 to 13 Dec 10:55 IST; the clean rerun drivers are rerun/run_rerun.py, rerun/rerun_amend2_base.py, rerun/rerun_fidelity.py, rerun/rerun_amend2_after.py, rerun/rerun_fix2.py, rerun/rerun_amend3.py and rerun/rerun_amend4.py. The AMENDMENT-4 driver (scripts/amend4_driver.py) ran on 13 Dec from 13:59 to 14:04 IST and the AMENDMENT-5 driver (scripts/amend5_driver.py) from 14:07 to 14:24 IST, CPU only. validate_amend4.py takes about 30 s and validate_amend5.py about 4 minutes on this laptop.

Website:

```
cd website && npm ci && npm run build && npm run check && npm run preview
```

## Evidence labels

- actual local execution: tier 1 generation and judging (results/sealed/, results/amend-1/), the analysis (results/extension/analysis.json), the 159-row development slice and the second judge (results/amend-2/, results/amend-2/rejudge/, results/amend-2/analysis-after.json), the AMENDMENT-3 Llama-3.1-8B-Instruct run 0, both judges and its analyses (results/amend-3/)
- actual local execution, fix round 2: results/fix-2/zero-compute.json and results/fix-2/data-notes.json (from existing files, no new generation)
- actual local execution, fix round 3: results/amend-4/decomposition.json, results/amend-4/zero-compute.json and results/amend-5/coverage.json (from stored files, no model call)
- locally frozen: PROTOCOL.md and its code (results/freeze.json); AMENDMENT-1.md (results/amend-1/freeze.json); AMENDMENT-2.md (results/amend-2/freeze.json); AMENDMENT-3.md (results/amend-3/freeze.json); AMENDMENT-4.md (results/amend-4/freeze.json); AMENDMENT-5.md (results/amend-5/freeze.json)
- separately implemented local validation: validate/validate_extension.py, validate/validate_amend2.py, validate/validate_fidelity.py, validate/validate_amend2_after.py, validate/validate_fix2.py, validate/validate_amend3.py, validate/validate_amend3_after.py, validate/validate_amend4.py, validate/validate_amend5.py
- clean rerun: results/rerun.json, results/amendment-2-rerun.json (non-match by 1.4e-17, reported), results/fidelity-rerun.json, results/amendment-2-after-rerun.json, results/fix-2-rerun.json, results/amendment-3-rerun.json, results/amendment-4-rerun.json
- authored diagnostic: findings/diagnostics.py, results/findings/diagnostics.json (written after the sealed analysis)
- locally QA checked: the website (qa/qa-report.json)
- unrun: tier 2 (7B SFT, 1B DPO, 1B SFT), runs 2 and 3, the 1B against 7B ordering tolerance, a human hand check of the judges, and the next design: an above-floor model (Qwen2.5-14B, 4-bit) screened on the development slice, several sampling runs, DeepSeek-R1 minus GPT-4o as its single pre-specified contrast (more than a day of laptop time)
- Public website: [interactive study](https://harsh-refusalbench-measurement.dhruv249983.chatgpt.site)

## Limits

- Two evaluated checkpoints from two families, each one 4-bit checkpoint, neither shown to beat the best constant code (upper bounds 0.4 and 2.1 points); the generator results say nothing about models above that floor. Llama has one sampling run.
- A different judge from the paper's and 4-bit weights; the first judge decides 995 (run 0) and 1,018 (run 1) of 1,441 replies; neither judge was checked against human labels, and the 88.4% agreement is between two local models. The released prompt lacks the precedence list in the paper's Appendix I.1.3.
- The generator decision rests on an additive model; the within-cell check still pools one generator effect across cells and is inconclusive. The 10 point margin was set from detectability; gaps near 5 points are not ruled out. Simulated coverage of the simultaneous intervals was about 2 points under the nominal 95% (1.4 to 1.8 Monte Carlo SEs), under the additive model only.
- The decomposition's best constant is chosen on the same refused rows it is scored on; it is re-chosen inside every resample, and the point choice differs in 27% to 57% of draws across rows.
- Two sampling runs for OLMo, one for Llama; the AMENDMENT-2 analyses were chosen after the primary result and do not change the sealed decision. Several analyses ran on the same replies; the simultaneous intervals cover the six pairs within one analysis only.
- Only RefusalBench-NQ is tested.

## Licences and credits

Our code: MIT (LICENSE). RefusalBench-NQ data and RefusalBench code: Apache-2.0, by the paper's authors. OLMo-2 checkpoints: Apache-2.0, Allen Institute for AI. Judges: qwen2.5 (Apache-2.0) and gemma2 (Gemma Terms of Use), run locally, no weights redistributed. Llama-3.1-8B-Instruct (AMENDMENT-3): Llama 3.1 Community License, run locally, no weights redistributed. Website kit, fonts and tools: THIRD_PARTY_NOTICES.md. Data and model sources with revisions: DATA_AND_LICENSES.md.

An independent study of RefusalBench (EACL 2026); not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

## Publication copy

Read SOURCE_RELEASE_NOTES.md for path substitutions, omitted private execution receipts, and the distinction between published-copy checks and original execution seals. Set REFUSALBENCH_DATASET to the pinned dataset file when building and checking the website.
