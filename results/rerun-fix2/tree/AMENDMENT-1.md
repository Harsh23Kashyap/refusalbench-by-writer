# AMENDMENT-1: resume tier 1 after the laptop reboot

Written 2026-12-10 at about 23:40 IST, before any cohort reply was judged or scored. Locally hash-sealed in results/amend-1/freeze.json together with the two scripts below. PROTOCOL.md and every file in results/freeze.json are unchanged (check-seal PASS).

## What happened

- The sealed tier 1 launcher (scripts/launch_extension.py, started 11:47:50) fetched the 7B DPO model (rc 0 at 12:20:04) and started scripts/run_sealed.py 1 through prt heavy at 12:20:04.
- The laptop rebooted at about 20:38. Every process stopped; no exit record, no tier 1 receipt and no jobs.jsonl were written.
- Kept as first outputs, read only: results/sealed/olmo2-7b-dpo-s0-cohort-replies.jsonl with 565 complete reply lines, the first 565 of the 1,441 cohort ids in file order, all run seed 0, every line valid JSON ending in a newline. The progress file beside it has 566 lines: it records cohort index 565 as finished at 20:03:10, but no reply line for that id exists on disk (the reply write was lost in the reboot). Index 565 is therefore not a finished row and is generated again.
- Timing of the first attempt, measured: mean 49.0 s per reply, median 22.8 s, over 565 replies, with the GPU shared by other packages. The longest pause between two progress lines was 7,267 s (after index 549); cause not recorded.

## Why the sealed runner cannot continue

scripts/run_sealed.py stops when a job has replies but no done marker, and src/rb/generate.py opens its output in exclusive mode. PROTOCOL.md Failure handling asks for an amendment and a new run directory in that case.

## Change

- New run directory results/amend-1/. Driver scripts/resume_amend1.py, started detached; each expensive call goes through prt heavy with its own gzip receipt in results/amend-1/receipts/ (generate PRT_HEAVY_GB=8, judge PRT_HEAVY_GB=6).
- For each tier 1 job (OLMo-2-1124-7B-DPO, sampling runs 0 and 1, cohort), the driver collects the complete reply lines that already exist (the sealed file, then earlier resume parts) and generates only the missing cohort ids into a new part file, results/amend-1/<job>-part<k>-replies.jsonl, with the sealed entry point rb.cli generate, the same model directory and the same run seed. A final line cut by a crash is skipped and left in place, never repaired. Row seeds depend only on the run seed and the row id, so a resumed row receives the seed it would have had without the interruption. If the laptop stops again, running the driver again continues from the files on disk.
- When all 1,441 ids of a job exist, the driver writes results/amend-1/<job>-replies.jsonl in cohort id order and an assembly record (<job>-assembly.json) with the number of rows taken from each source file and their sha256. Judging uses the sealed rb.cli judge on that file, part by part in the same way. If the judge server is unavailable, the driver waits 10 minutes and retries into a new part file, at most 6 times, as PROTOCOL.md Failure handling describes.
- scripts/analyze_amend1.py runs the sealed scripts/analyze.py unchanged except for its input directory (results/amend-1/ in place of results/sealed/). Output: results/extension/analysis.json.
- The driver writes results/extension-run.json when the analysis ends, or a kept failure record if a step fails.

## Not changed

Question, hypothesis, cohort, models, generation settings, judge, primary endpoint (both sampling runs averaged), the 10-point margin, 10,000 source-cluster resamples, secondary measures and rerun tolerance are as sealed. Tiers 2 and 3 stay as sealed and are not started by this driver.

## Cost and the open decision

Remaining for tier 1: 876 replies for run 0 and 1,441 for run 1, 2,317 in total. At the measured 49.0 s mean that is about 31.5 hours of generation plus judging. This amendment does not shorten the primary endpoint to run 0 only; that would change the sealed endpoint and is left to Harsh or the orchestrator. Until tier 1 finishes, the primary endpoint is unrun and is not estimated from a partial run.
