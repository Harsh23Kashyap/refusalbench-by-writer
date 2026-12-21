# IDEAS

## Candidates

1. Generator dependence of the score (chosen). For each evaluated model, estimate refusal accuracy on the items each generator wrote, holding source question and class by intensity fixed, and report the six pairwise gaps with simultaneous source-cluster intervals. Consequence: if gaps are large, a RefusalBench score is partly a property of the generator mix; if they are small, the authors can state that the engine is generator-robust at a stated margin. Uses the released generator_model field, needs no new labels, and runs at the paper's scale.
2. Cluster-correct uncertainty. Recompute the paper's metrics with a source-cluster bootstrap next to a row bootstrap on the same replies, to show how much Appendix G's unstated unit matters. Cheap and certain to produce a number, but it changes interval widths, not conclusions, unless the ratio is large.
3. Sampling spread at temperature 1.0. Rerun one checkpoint several times with fresh sampling to bound the 3.4x DPO over SFT ratio at 7B. Useful for the paper's RQ3 claim, but a difference between two separately trained checkpoints cannot be read causally, so it tests reproducibility, not the effect of DPO.
4. Precedence list ablation. Run the paper's printed prompt (with the "Precedence Order for Refusal" list) against the released prompt on the same items and checkpoint. It answers which prompt produced the reported numbers only indirectly, and it changes the paper's method rather than testing its result.
5. Judge dependence. Score the same replies with two local judges and with pattern matching only, and report how many refusal and answer verdicts change. Bears on question 2 (what a checker misses without the correct answers), but the paper's judge is unavailable, so it cannot say how far Claude-4-Sonnet's verdicts move.
6. Duplicate-input ceiling. Count the identical-input groups and conflicting gold labels as a hard ceiling on achievable accuracy. A deterministic data property of 36 rows; reported as a data note, not as a finding.

## Novelty check

About 10 minutes of search on 2026-12-10 through the arXiv API (export.arxiv.org), with queries on LLM-generated benchmarks and generator bias, self-preference in generated tests, abstention in retrieval-augmented generation, and the title RefusalBench. The closest work:

- Chen et al. 2025, "When LLMs Benchmark Themselves: Deconstructing Self-Bias in Automated Evaluation", https://arxiv.org/abs/2509.26600. LLM-generated test sets favor the generator itself (machine translation). It measures self-bias, where the generator is also the evaluated model; it does not test cross-generator difficulty for third-party models, and it does not use refusal benchmarks.
- Panickssery, Bowman, Feng 2024, "LLM Evaluators Recognize and Favor Their Own Generations", https://arxiv.org/abs/2404.13076. Judge self-preference, not test-author effects.
- "Self-Preference Bias in Rubric-Based Evaluation of Large Language Models", https://arxiv.org/abs/2604.06996. Judge-side bias with objective rubrics.
- Kirichenko et al. 2025, "AbstentionBench: Reasoning LLMs Fail on Unanswerable Questions", https://arxiv.org/abs/2506.09038. Abstention across 20 datasets; items are not written by several generators, so generator dependence cannot be measured.
- "Unanswerability Evaluation for Retrieval Augmented Generation" (UAEval4RAG), https://arxiv.org/abs/2412.12300. Synthesizes unanswerable RAG queries; reports no breakdown by generating model.
- "Prompt-Based Abstention Fails Under Misleading Context" (GRAB-RAG), https://arxiv.org/abs/2608.22228. Small frozen RAG models and misleading context; single construction pipeline.
- Wen et al. 2024, "Know Your Limits: A Survey of Abstention in Large Language Models", https://arxiv.org/abs/2407.18418. Survey; no generator analysis.
- The RefusalBench paper itself, https://arxiv.org/abs/2510.10390 (Section 4.2, Figure 3): generator pass rates and self versus cross verification, not evaluated-model scores by generator.
- Jomaa, Zahreddine, Assaf, course reproduction, https://github.com/MohamadJomaa/refusalbench: Qwen1.5-7B-Chat rerun with a Gemini judge; no generator breakdown.
- A same-name paper, "RefusalBench: Why Refusal Rate Misranks Frontier LLMs on Biological Research Prompts", https://arxiv.org/abs/2605.21545, is unrelated (biology safety refusals).

No searched work reports an evaluated model's accuracy by generator on a multi-generator benchmark with the source item held fixed. The search covered arXiv only; a paper outside arXiv could exist.

## Chosen hypothesis

Mechanism: each generator turns the same lever into text in its own style (how explicit the planted defect is, how much of the passage it rewrites, how closely the wording points at a refusal code). Generators already differ in how often their items pass the other three verifiers, and Claude-4-Sonnet's items show the largest self-versus-cross verification gap. If item style varies by generator, an evaluated model's chance of naming the exact refusal code should vary by generator even for the same source question, class and intensity.

Hypothesis H1: for OLMo-2-1124-7B-DPO on the 90 held-out sources, at least one of the six generator pairs differs in refusal accuracy after source and class-by-intensity fixed effects, with a simultaneous 95% source-cluster interval that excludes zero.

Outcomes that can be told apart:
- H1 supported: one or more simultaneous intervals exclude zero. The size of the largest gap in points is the headline, with its interval.
- Generator-robust: all six simultaneous intervals lie inside plus or minus the equivalence margin fixed in PROTOCOL.md from the power check.
- Inconclusive: neither. Reported with the minimum detectable gap, and eligible for one sealed amendment (more sampling runs on the same rows) that can make it conclusive.

A secondary check of the same mechanism: if gaps come from generator style, the gap ordering should repeat across sampling runs of the same checkpoint and, more weakly, for a second model family (Llama-3.1-8B-Instruct). A gap that appears in one run only points to sampling noise, not the generator.
