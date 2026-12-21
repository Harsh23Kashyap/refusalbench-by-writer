# GAP

## Demonstrated

RefusalBench (Muhamed, Ribeiro, Dreyer, Smith, Diab, EACL 2026) builds grounded QA test items by perturbing a base question and its passage with 176 written levers in 6 classes and 3 intensities. Four LLM generators (Claude-4-Sonnet, DeepSeek-R1, GPT-4o, Nova-Pro) each write perturbations, all four verify every item, and only unanimous passes are kept. RefusalBench-NQ is a stratified sample of 1,600 such items from 100 NaturalQuestions sources, 400 per generator. On it the paper shows:

- Selective refusal is hard: the best refusal accuracy is 73.0% (Claude-4-Sonnet), and many models over-refuse or under-refuse (FRR and MRR correlate at r = -0.78).
- Refusal skill grows with scale in the OLMo-2 DPO family, "5.1% to 19.3%" from 1B to 32B, while Qwen-1.5 stays below 17% at every size.
- DPO checkpoints refuse correctly more often than SFT checkpoints at most sizes, "largest gain at 7B (3.4x improvement)".
- Generators differ in how often their items pass verification (DeepSeek-R1 highest, Nova-Pro lowest), and self-verification is more lenient than cross-verification (NQ average 91.0% vs 82.1%).

Assumptions behind these numbers: one sampling run per model at temperature 1.0; Claude-4-Sonnet as the judge of every reply; a bootstrap of 1,000 resamples whose unit is not stated (Appendix G); and the theory in Section 3.1 assumes fresh i.i.d. items per round, while the released benchmark is one fixed sample.

## Reproducible here

- Data: the full RefusalBench-NQ release (1,600 rows, Apache-2.0) is cached with its hash, so every run uses the paper's own items at the paper's own scale.
- Models: the paper's open checkpoints allenai/OLMo-2-0425-1B-DPO and allenai/OLMo-2-1124-7B-DPO (Apache-2.0), plus the matching SFT checkpoints, run under MLX on the laptop GPU (1B in bfloat16, 7B in 4 bits). Llama-3.1-8B-Instruct from the paper's grid is available as an ungated 4-bit MLX mirror.
- Not reproducible: the Claude-4-Sonnet judge (paid API), the frontier model rows, the 13B and 32B OLMo rows within the time box, and the benchmark construction itself (paid generator and verifier calls). No model replies or judge outputs were released, so nothing can be re-scored exactly; every number here comes from fresh local generation.

## Weakness

1. The paper never asks whether a model's score depends on which generator wrote the item. Generators already differ in verification pass rates and self-leniency, and item style can carry a generator's fingerprint (shown for machine translation test sets by Chen et al. 2025, arXiv 2509.26600). If a model's refusal accuracy changes by several points between generator subsets after holding source question, class and intensity fixed, then the benchmark score depends on the generator mix, and any single-generator version of the engine would give different headline numbers. This is the one question the release can answer with no new labels, because generator_model is a released field.
2. The uncertainty in Appendix G does not name its resampling unit. The 1,600 rows share 100 source questions, so a row-level bootstrap understates the error when rows from one source succeed or fail together.
3. One sampling run per model at temperature 1.0 leaves run-to-run variation unmeasured, so the 3.4x DPO over SFT ratio at 7B (4.8% vs 16.4%, a figure reading) has no stated spread.
4. Two documentation gaps that affect reruns: the paper's evaluation prompt has a refusal precedence list that the released code lacks, and Section 4.2 says DPO helps refusal "across all scales" while Figure 10 labels the 1B gap -4.0%.
5. A data note, not evidence: 17 groups of rows (36 rows) share identical inputs, and one group carries two different gold labels, so one of those rows is wrong for any reply.

## Prior work

- The paper itself reports generator pass rates and self versus cross verification (Section 4.2, Figure 3), which is about item construction, not about how evaluated models score on each generator's items.
- Chen et al. 2025, "When LLMs Benchmark Themselves" (arXiv 2509.26600), show LLM-generated test sets favor the model that generated them, using machine translation. That is self-bias of a generator scoring itself; RefusalBench's evaluated open models are not the generators, so the question here is cross-generator difficulty, not self-preference.
- Panickssery et al. 2024 (arXiv 2404.13076) and later rubric work (arXiv 2604.06996) study judges favoring their own outputs; this concerns the judge, not the test author.
- A course reproduction (Jomaa, Zahreddine, Assaf, github.com/MohamadJomaa/refusalbench, no license) reran Qwen1.5-7B-Chat on RefusalBench-NQ with a Gemini judge and added a diagnose-first prompt and internal signals; it reports no breakdown by generator.
- Abstention benchmarks such as AbstentionBench (arXiv 2506.09038), UAEval4RAG (arXiv 2412.12300) and GRAB-RAG (arXiv 2608.22228) do not use multiple generators for the same items, so they cannot measure generator dependence.

## Outcomes

- Useful: a fixed-effects estimate of each generator pair's refusal-accuracy gap for OLMo-2-7B-DPO on the 90 cohort sources, with simultaneous 95% source-cluster intervals. Either at least one interval excludes zero (the score depends on who wrote the test, with the size in points), or all six lie inside a stated margin (for this one checkpoint and judge, adjusted gaps of that size or more are excluded; this says nothing about other models). Both outcomes change how the benchmark's numbers can be quoted.
- Also useful: the cluster bootstrap standard error beside the row bootstrap on the same replies, and the spread of refusal accuracy across two sampling runs.
- Tie or inconclusive: intervals that straddle zero and also exceed the margin. That outcome is reported as such, with the minimum detectable gap from the power check.
- Failure: the local baseline lands far outside the stated tolerance on the full benchmark, in which case generator gaps are reported only as properties of this local setting.
