# Data and licences

| Item | Source and revision | Licence | Where it is kept |
|---|---|---|---|
| RefusalBench-NQ, refusalbench-nq.jsonl (1,600 rows) | https://huggingface.co/datasets/aashiqmuhamed/RefusalBench-NQ at b3684f805563e6ce465e7e9b055b840a48f519c2, sha256 d1bddaec4fdb7e0e2e7bf9a520ef104c3758800fc16769ac6e34baef0d90d1ed | Apache-2.0 | shared cache, outside the package; src/rb/data.py checks the sha256 |
| RefusalBench code (evaluation prompt, judge prompt, scoring rules) | https://github.com/aashiqmuhamed/refusalbench at ff92b1b8467fe8eb3ba782850cc74b91a050c0ce | Apache-2.0 | shared cache clone; the prompts used are reproduced in src/rb/prompts.py with this notice |
| allenai/OLMo-2-1124-7B-DPO (evaluated model, 4-bit MLX) | https://huggingface.co/allenai/OLMo-2-1124-7B-DPO at e34ea60adff2e575f4fe7569eaffd1b28509b6fd; hashes in environment/models/allenai-OLMo-2-1124-7B-DPO-e34ea60.json | Apache-2.0 | shared cache |
| allenai/OLMo-2-0425-1B-DPO (development runs only) | https://huggingface.co/allenai/OLMo-2-0425-1B-DPO at c4b0485961ab24c2433b090f3b922f0913a9290f; hashes in environment/models/allenai-OLMo-2-0425-1B-DPO-c4b0485.json | Apache-2.0 | shared cache |
| mlx-community/Meta-Llama-3.1-8B-Instruct-4bit (tier 3, AMENDMENT-3 run 0, 12 Dec 23:15 to 13 Dec 10:55 IST, rc 0) | https://huggingface.co/mlx-community/Meta-Llama-3.1-8B-Instruct-4bit at 241a666dad6cb93c8ff213d39a7f34a36bf26db4 (ungated mirror, no login; downloaded 12 Dec, rc 0) | Llama 3.1 Community License (Meta) | shared cache; weights never copied into the package; replies only in results/amend-3/ |
| qwen2.5:7b-instruct-q4_K_M (local judge) | ollama library | Apache-2.0 | ollama model store |
| gemma2:9b-instruct-q4_K_M (AMENDMENT-2 second judge; re-labelled 2,121 replies, finished 12 Dec) | ollama library | Gemma Terms of Use (Google) | ollama model store; outputs only in results/amend-2/rejudge/ |
| Model replies and judgments (results/) | produced locally by this study | MIT with the code; item text inside them stays under Apache-2.0 | results/ |

Weights and the dataset are larger than the package budget and are never copied into it. The website shows shortened item text with capitalised name runs replaced by "(name removed)". RefusalBench-GaRAGe (CC-BY-NC-4.0) is not used. The course reproduction at github.com/MohamadJomaa/refusalbench has no licence; it is cited only and no file is copied.

Fix round 3 (AMENDMENT-4 and AMENDMENT-5) used no new data or model: every number comes from the stored replies, judgments and the released dataset listed above.
