# SOURCES

All sources were accessed on 2026-12-10. Local copies sit in the shared cache, not in this package.

## Paper under study

- Muhamed, Ribeiro, Dreyer, Smith, Diab. "RefusalBench: Generative Evaluation of Selective Refusal in Grounded Language Models". EACL 2026, Volume 1, pages 6811 to 6856. doi 10.18653/v1/2026.eacl-long.321. PDF https://aclanthology.org/2026.eacl-long.321.pdf, 46 pages, sha256 d4e14d1457855fb313c5a87693a6b13b5febc77cd134cdaa559784ed6af20ad2. License: CC BY 4.0 (ACL Anthology). Used for: full reading, reported numbers, method and prompts.
- Same paper, arXiv 2510.10390v1 (12 Oct 2025), https://arxiv.org/abs/2510.10390, PDF 44 pages, sha256 37320d8379c671b6f9fbf2ca964cc7c006d8d272b03b8c2e6bc2d29b2afb9d7d; source bundle sha256 ab7c746cf2a51e412f914038f7d59cda170281b3fd46f07774d4ae4fa7caa9ad. Used for: checking that the key numbers (5.1% to 19.3%, 3.4x, 73.0%, 93.1%, n=1,000) match the EACL version. They do.

## Code and data

- Code: https://github.com/aashiqmuhamed/refusalbench, commit ff92b1b8467fe8eb3ba782850cc74b91a050c0ce (2026-05-30). License: Apache License 2.0 (LICENSE file). Used for: evaluation prompt, judge prompt, scoring rules (answer counted correct at judge score 4 or 5; refusal correct on exact code match), metric definitions.
- Data: RefusalBench-NQ, https://huggingface.co/datasets/aashiqmuhamed/RefusalBench-NQ, revision b3684f805563e6ce465e7e9b055b840a48f519c2, file refusalbench-nq.jsonl (1,600 rows, sha256 d1bddaec4fdb7e0e2e7bf9a520ef104c3758800fc16769ac6e34baef0d90d1ed). License: Apache-2.0 (dataset card). Used for: all reproduction and extension inputs.
- Not used: RefusalBench-GaRAGe, https://huggingface.co/datasets/aashiqmuhamed/RefusalBench-GaRAGe, revision bd78827d9eea5d9bb70a6424856e0120f265d886, CC-BY-NC-4.0.

## Models named for later stages (not yet downloaded)

- allenai/OLMo-2-1124-7B-DPO, https://huggingface.co/allenai/OLMo-2-1124-7B-DPO, revision e34ea60adff2e575f4fe7569eaffd1b28509b6fd, Apache-2.0, not gated. The paper's Table 3 lists this checkpoint.
- allenai/OLMo-2-0425-1B-DPO, allenai/OLMo-2-1124-7B-SFT, allenai/OLMo-2-0425-1B-SFT on Hugging Face (listed by the Hub search API). Revisions and hashes will be recorded when downloaded.

## Related work by the same group

- Jain, Dhanasekaran, Diab. "From Complexity to Clarity: AI/NLP's Role in Regulatory Compliance". Findings of ACL 2025. doi 10.18653/v1/2025.findings-acl.1366. PDF https://aclanthology.org/2025.findings-acl.1366.pdf, 13 pages, sha256 b052e41abab63e599b4d2ebeea57cea904db3bdd7928a1de3406acc084140dcd. License: CC BY 4.0 (ACL Anthology). Used for: abstract and scope only (a survey; footnote 1 says it focuses on data-protection regulations).
- Nagarajan, Panesar, Yang, Diab, Smith, Muhamed. "Write Once, Check Many: Reusable Ledgers for Post-Hoc Policy Compliance Auditing of Agent Trajectories". arXiv 2610.24483v1. Code https://github.com/ashwin-333/reusable-ledgers (MIT License). Used for: candidate screening only.

## Prior reproduction (cited, not copied)

- Jomaa, Zahreddine, Assaf. "Reading, Not Asking: selective refusal in a small grounded model", course project, https://github.com/MohamadJomaa/refusalbench (latest commit 2026-10-21). No LICENSE file (HTTP 404 for LICENSE and LICENSE.md), so nothing from it is copied or run. Used for: novelty check only. Its README reports a Qwen1.5-7B-Chat rerun on RefusalBench-NQ with a Gemini judge (770 of 1,600 replies graded) and two extensions (a diagnose-first prompt and model-internal signals); it reports no breakdown by generator model.

## Candidate screening sources

- arXiv API author query "Mona Diab" (export.arxiv.org), used to list 2023 to 2026 papers.
- SimBA, arXiv 2510.17998v1; repository https://github.com/nishantsubramani/simba, commit c6c09974fde908b43320ff9032c50ac7991ac1da, README only, no LICENSE.
- LLM Microscope, arXiv 2510.04013v1; repository https://github.com/jiarui-liu/LLM-Microscope, empty on 2026-12-10.
- Personal Information Parroting in Language Models, arXiv 2602.20580v1; no repository link in the text.
- Automatic Generation of Model and Data Cards, arXiv 2405.06258v2; repository https://github.com/jiarui-liu/AutomatedModelCardGeneration, no LICENSE at the repository root on either common default branch name.
- Taming Object Hallucinations with Verified Atomic Confidence Estimation, arXiv 2511.09228v1; no repository link of its own.
- OpenAlex works search (api.openalex.org), used to confirm the survey's doi and authors.

## Official pages

- Faculty page: https://lti.cmu.edu/people/faculty/diab-mona.html. Used for: title, department, bio.
- MSAII program page: https://lti.cmu.edu/academics/masters-programs/msaii.html. Used for: the official title of course 17-762.
