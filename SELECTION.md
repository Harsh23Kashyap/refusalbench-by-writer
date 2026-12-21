# SELECTION

Professor: Mona T. Diab, Language Technologies Institute, Carnegie Mellon University. Checked 2026-12-10.

The study topic was set before scouting: her group's work on compliance and on when grounded models should refuse. RefusalBench (EACL 2026) was the planned paper; every candidate below, including it, was run through the same gate. Authorship was checked on the arXiv author list and the paper's first page. Licenses were read from the LICENSE file in each repository, or from the dataset card when the dataset has no separate file.

Feasibility gate (all must pass): professor is an author, paper is open access, code is public with a license, data is public with a license, the primary experiment fits a CPU or MPS Apple laptop (M4 Pro, 48 GB) with free tools and no paid API, and the effect still shows at the scale the laptop allows.

Substance scores: scientific value 30, centrality to her group 25, headroom for a new result 20, scale invariance 15, application and fit 10.

## 1. RefusalBench: Generative Evaluation of Selective Refusal in Grounded Language Models (chosen)

- Venue and year: EACL 2026 (Volume 1, Long Papers), pages 6811 to 6856, doi 10.18653/v1/2026.eacl-long.321; arXiv 2510.10390v1 (12 Oct 2025).
- Authors: Aashiq Muhamed (CMU), Leonardo F. R. Ribeiro (Amazon AGI), Markus Dreyer (Amazon AGI), Virginia Smith (CMU), Mona T. Diab (CMU). Diab is last author of 5.
- Open access: https://aclanthology.org/2026.eacl-long.321.pdf and https://arxiv.org/abs/2510.10390
- Code: https://github.com/aashiqmuhamed/refusalbench at commit ff92b1b8467fe8eb3ba782850cc74b91a050c0ce (2026-05-30). LICENSE file: Apache License 2.0.
- Data: https://huggingface.co/datasets/aashiqmuhamed/RefusalBench-NQ at revision b3684f805563e6ce465e7e9b055b840a48f519c2; card license apache-2.0; 1,600 rows from 100 source questions, 400 rows per generator model. RefusalBench-GaRAGe is CC-BY-NC-4.0 and is not used.
- No model outputs or judge outputs are released, so exact re-scoring is not possible; the reproduction must rerun open models.
- Gate: authorship pass; access pass; artifact pass (Apache-2.0); data pass (Apache-2.0); compute pass: the paper's open models allenai/OLMo-2-0425-1B-DPO and allenai/OLMo-2-1124-7B-DPO (Apache-2.0, safetensors, not gated) run locally in 4-bit or bfloat16, and the judge can be a local model; scale pass: the full 1,600-row benchmark fits, so the reproduction runs at the paper's own data scale. The paper's judge (Claude-4-Sonnet) is a paid API and is replaced by regex parsing of refusal codes plus a local judge for unclean replies; this changes the measurement and is recorded as a fidelity limit.
- Scores: value 26, centrality 22, headroom 17, scale invariance 13, fit 9. Total 87 of 100.
- Why it won: it is her group's evaluation work on when a grounded model should refuse, which is the deployment question in compliance settings, and it is the one candidate that passes every gate. Headroom: the paper's Appendix G reports bootstrap errors from 1,000 resamples without saying the resampling unit, although the 1,600 rows share 100 source questions, and the paper never asks whether a model's score depends on which of the four generator models wrote a test item. That second question asks how much a benchmark built by LLM generators and verifiers misses or distorts without any new human labels.

## 2. Write Once, Check Many: Reusable Ledgers for Post-Hoc Policy Compliance Auditing of Agent Trajectories (runner-up, fails data gate)

- Venue and year: arXiv 2610.24483v1, 17 Oct 2026 (no venue stated).
- Authors: Ashwin Nagarajan, Gursimran Panesar, Alicia Yang, Mona T. Diab, Virginia Smith, Aashiq Muhamed, all Carnegie Mellon University. Diab is 4th of 6.
- Open access: https://arxiv.org/abs/2610.24483
- Code: https://github.com/ashwin-333/reusable-ledgers; LICENSE file: MIT License, copyright 2026 the six authors.
- Data: tau-bench and tau2-bench (MIT, per the paper's license paragraph). SHADE-Arena transcripts "come from its private split", and the paper says "we use all of these for research only and do not redistribute transcripts".
- Gate: authorship, access and code pass; data partial (the SHADE-Arena results cannot be rebuilt from public data); compute partial (12B and 31B readers plus a trained writer model; a 12B reader in 4-bit fits the laptop, writer training does not fit the time box).
- Scores: value 25, centrality 20, headroom 15, scale invariance 7, fit 10. Total 77 of 100.
- Why it lost: strongest fit to "regulatory compliance" of all candidates, but the headline SHADE-Arena numbers rest on a private split.

## 3. From Complexity to Clarity: AI/NLP's Role in Regulatory Compliance (fails artifact gate)

- Venue and year: Findings of ACL 2025, doi 10.18653/v1/2025.findings-acl.1366.
- Authors: Jivitesh Jain, Nivedhitha Dhanasekaran, Mona Diab, all Carnegie Mellon University. Diab is last of 3.
- Open access: https://aclanthology.org/2025.findings-acl.1366.pdf (13 pages, sha256 b052e41abab63e599b4d2ebeea57cea904db3bdd7928a1de3406acc084140dcd).
- Code and data: none; it is a survey. Footnote 1: "we focus on data-protection regulations".
- Gate: artifact fail, data fail. No experiment to reproduce.
- Scores: value 12, centrality 20, headroom 5, scale invariance 0, fit 10. Total 47 of 100.
- Role: this is her group's compliance paper. Any mention of it describes it as a survey of data-protection compliance.

## 4. SimBA: Simplifying Benchmark Analysis Using Performance Matrices Alone (fails artifact gate)

- Venue and year: Findings of EMNLP 2025 (arXiv comment), arXiv 2510.17998v1.
- Authors: Nishant Subramani, Alfredo Gomez, Mona Diab, all CMU LTI. Diab is last of 3.
- Open access: https://arxiv.org/abs/2510.17998
- Code: https://github.com/nishantsubramani/simba at commit c6c09974fde908b43320ff9032c50ac7991ac1da (2026-03-19) contains only README.md: "Code coming soon; check back ~ April 1st 2026". No LICENSE file.
- Gate: artifact fail (no code), license fail.
- Scores: value 20, centrality 18, headroom 12, scale invariance 12, fit 4. Total 66 of 100.

## 5. LLM Microscope (arXiv 2510.04013; fails artifact gate)

- Venue and year: arXiv 2510.04013v1, 5 Oct 2025 (preprint).
- Authors: Jiarui Liu, Jivitesh Jain, Mona Diab, Nishant Subramani, all Carnegie Mellon University. Diab is 3rd of 4.
- Open access: https://arxiv.org/abs/2510.04013
- Code: https://github.com/jiarui-liu/LLM-Microscope; a shallow clone on 2026-12-10 returned an empty repository with no commits, so no code and no LICENSE.
- Gate: artifact fail.
- Scores: value 21, centrality 17, headroom 13, scale invariance 11, fit 6. Total 68 of 100.

## 6. Personal Information Parroting in Language Models (fails artifact gate)

- Venue and year: Findings of EACL 2026 (arXiv comment), arXiv 2602.20580v1.
- Authors: Nishant Subramani (CMU LTI), Kshitish Ghate (University of Washington), Mona Diab (CMU LTI). Diab is last of 3.
- Open access: https://arxiv.org/abs/2602.20580
- Code and data: no repository link in the arXiv v1 text.
- Gate: artifact fail.
- Scores: value 20, centrality 18, headroom 12, scale invariance 8, fit 8. Total 66 of 100. Privacy fits the data-protection theme, but nothing is released to build on.

## 7. Automatic Generation of Model and Data Cards: A Step Towards Responsible AI (fails license gate)

- Venue and year: NAACL 2024 (oral), arXiv 2405.06258v2.
- Authors: Jiarui Liu (CMU), Wenkai Li (CMU), Zhijing Jin (MPI and ETH Zurich), Mona Diab (CMU). Diab is last of 4.
- Open access: https://arxiv.org/abs/2405.06258
- Code: https://github.com/jiarui-liu/AutomatedModelCardGeneration exists (HTTP 200); no LICENSE file at the repository root on either of the two common default branch names (HTTP 404 for both on 2026-12-10). Third-party code without a license may be used only in private/.
- Gate: license fail for public reuse; compute partial (the pipeline calls large LLMs).
- Scores: value 18, centrality 16, headroom 10, scale invariance 8, fit 7. Total 59 of 100.

## 8. Taming Object Hallucinations with Verified Atomic Confidence Estimation (fails artifact and compute gates)

- Venue and year: arXiv 2511.09228v1, 12 Nov 2025 (cs.CV).
- Authors: Jiarui Liu (CMU), Weihao Xuan (University of Tokyo), Zhijing Jin (University of Toronto), Mona Diab (CMU). Diab is last of 4.
- Open access: https://arxiv.org/abs/2511.09228
- Code: no repository link of its own in the arXiv v1 text (it links LLaVA and CogVLM2 only).
- Gate: artifact fail; compute partial (multimodal LLMs).
- Scores: value 19, centrality 15, headroom 11, scale invariance 6, fit 3. Total 54 of 100.

## Chosen paper

Selected: RefusalBench (EACL 2026), candidate 1. It passes every gate and scores highest (87 of 100). Backup if a later stage finds a blocker: candidate 2 (Write Once, Check Many) restricted to its public tau-bench trajectories.

Reproduction target (reduced, not exact): RQ3 on RefusalBench-NQ, "OLMo shows monotonic improvement (5.1% to 19.3%)" in refusal accuracy and the DPO over SFT gain "with the largest gain at 7B (3.4x improvement)", rerun locally with OLMo-2 1B and 7B DPO and SFT checkpoints. Known fidelity limits: local judge instead of Claude-4-Sonnet, quantized weights, and unknown sampling seeds at the paper's temperature 1.0.
