# Errata

Sealed files are never edited. Each entry gives the sealed sentence, what is wrong with it, and the corrected reading. Unsealed files were corrected in place and are listed at the end.

## PROTOCOL.md (sealed 10 Dec 2026, results/freeze.json)

1. Sealed sentence: "generators are not spread evenly over sources and strata (733 of 1,125 source-class-intensity cells hold one row)."
   The counts describe the full 1,600-row release with 18 class-by-intensity strata (answerable rows included), not the population of the primary analysis. For the 956 unanswerable cohort rows (90 sources, 12 strata) there are 676 cells; 439 hold one row, and the 237 cells with two or more generators hold 517 rows. Source: results/fix-2/zero-compute.json, cell_counts; second implementation results/fix-2-validation.json; clean rerun results/fix-2-rerun.json.

2. Sealed sentence: "Source fixed effects and 12 class-by-intensity fixed effects remove that composition."
   The fixed effects give an additive adjustment for composition; they do not remove it. The adjustment assumes that source and stratum effects add and that a generator's effect is the same across sources and strata. The within-cell check in AMENDMENT-2 (inconclusive, upper bound 14.0 points) replaces the additive source and stratum effects with one fixed effect per source by class by intensity cell, so it drops the first assumption only: it still estimates one generator effect pooled across cells and does not test whether that effect varies between cells. (Wording of this entry corrected in fix round 3; the earlier version said the within-cell check drops the common-generator-effect assumption.)

## BASELINE_FIDELITY.md (not sealed; corrected in place in fix round 2)

3. Earlier sentence: "Pass on every tolerance stated above, for OLMo-2-1124-7B-DPO."
   The ordering tolerance (7B DPO above 1B DPO) was never run. Corrected reading: pass on every tolerance that was run (refusal accuracy and answer accuracy, on the development slice and on all 1,600 items); the 1B against 7B ordering tolerance is unrun. FINDINGS.md carried the same sentence and now uses the corrected reading.

## PROTOCOL.md (sealed 10 Dec 2026), decision label

4. Sealed sentence: "Equivalence margin for a tie: 10 points. 'No dependence beyond margin' if all six simultaneous intervals lie inside plus or minus 10 points."
   The 10 point margin was set from detectability, not from a gap that would matter, so the label is not an equivalence finding. Corrected reading: "no dependence beyond margin" means that, under the additive model, pairwise gaps above the simultaneous bounds (9.2 points for OLMo-2-7B-DPO pooled) are excluded; at this design's resolution the result is inconclusive. Beside it: the bound is 0.8 points inside the margin, all six intervals land inside together 54.7% of the time at a true gap of 0, each run alone is inconclusive, and 5 of 6 gaps change sign between runs (FINDINGS.md section 5).

## AMENDMENT-2.md (sealed 12 Dec 2026)

5. Sealed sentence (item 2): "no row id and no generator name, so the judge is blind to the generator."
   The prompts are not stored, so the records cannot confirm what the judge saw, and the writer's style stays visible in the item text. Corrected reading: the script omits the writer metadata from the judge prompt.

## AMENDMENT-3.md (sealed 12 Dec 2026)

6. Sealed sentences (Why, and item 4 (a) and its reading): "below the 17.8% a constant REFUSE_INFO_MISSING_IN_CONTEXT reply gets" and "both checkpoints fail to clear the 17.8% floor".
   17.8% is the best constant code on the 956 cohort rows, chosen on those same rows. On all 1,064 unanswerable items, the population of the paper's 5.1% to 19.3%, the best constant is REFUSE_CONTRADICTORY_CONTEXT at 17.6% (187 of 1,064); the full table is claim C55. A constant code also refuses every answerable item. Failing to clear the constant is not equality with it. Corrected reading: neither checkpoint is shown to beat the best constant code; the upper bounds allow +0.4 points (OLMo-2-7B-DPO, two runs pooled) and +2.1 (Llama-3.1-8B-Instruct, first judge), and OLMo run 0 under the second judge is below it (-5.6 to -0.1). The verdict labels in results/amend-3/ are kept as computed.

## Unsealed files corrected in fix round 2

- FINDINGS.md, "Control beside it": the 733 of 1,125 count is replaced by the 956-row counts above.
- FINDINGS.md and claims C4, C5 and C13: "held fixed" is replaced by "after an additive adjustment".
- Claim C17: the 7.3 to 10.6 range is a permutation reference range, not a source-cluster interval.
- Claims C16 to C24: the label "sealed secondary analysis (AMENDMENT-2)" is replaced by the standard evidence label, with a scope line saying the analyses were chosen after the primary result.

## Unsealed files corrected in fix round 3

- FINDINGS.md: "sit at the floor" is now "not shown to beat the best constant code", with the upper bounds; "no dependence beyond margin" is reported as inconclusive at this design's resolution; the two Llama intervals that miss zero by 0.6 points carry no decision label; the pattern-only score is described as counting judge-decided replies wrong with the denominator kept at 956; "H1 failed" is now "H1 was not supported"; the "same pair leads" sentence is removed.
- Claims C5, C13, C14, C17, C27, C28, C33, C37, C41, C45, C46 and C49 reworded (findings/claims_fix3.py); C16 to C24 carry a scope line naming AMENDMENT-2 as the analysis that added them.
