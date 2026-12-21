# Third-party notices

## Study inputs

- RefusalBench-NQ dataset (Muhamed, Ribeiro, Dreyer, Smith and Diab), https://huggingface.co/datasets/aashiqmuhamed/RefusalBench-NQ, revision b3684f805563e6ce465e7e9b055b840a48f519c2. Apache License 2.0. Item text shown on the website is shortened, and runs of capitalised words are replaced with "(name removed)".
- RefusalBench code, https://github.com/aashiqmuhamed/refusalbench, commit ff92b1b8467fe8eb3ba782850cc74b91a050c0ce. Apache License 2.0. Its evaluation prompt, judge prompt and scoring rules are used.
- allenai/OLMo-2-1124-7B-DPO, https://huggingface.co/allenai/OLMo-2-1124-7B-DPO. Apache License 2.0.
- allenai/OLMo-2-0425-1B-DPO, https://huggingface.co/allenai/OLMo-2-0425-1B-DPO. Apache License 2.0 (development runs).
- qwen2.5:7b-instruct (Qwen team, Alibaba Cloud) through ollama, used as the local judge. Apache License 2.0.
- gemma2:9b-instruct (Google) through ollama, the AMENDMENT-2 second judge. Gemma Terms of Use; no weights are redistributed, only judge labels.
- Meta-Llama-3.1-8B-Instruct (Meta), 4-bit MLX conversion by mlx-community, https://huggingface.co/mlx-community/Meta-Llama-3.1-8B-Instruct-4bit, the AMENDMENT-3 second evaluated model. Llama 3.1 Community License; Llama 3.1 is licensed under the Llama 3.1 Community License, Copyright (c) Meta Platforms, Inc. All Rights Reserved. No weights are redistributed; its replies stay in results/amend-3/.
- MLX and mlx-lm (Apple, MIT License), NumPy, pandas and SciPy (BSD-3-Clause), huggingface_hub (Apache-2.0), PyTorch (BSD-3-Clause) and safetensors (Apache-2.0) for the one-time weight conversion, pytest (MIT). Versions are pinned in environment/uv.lock.

## Website

- tasteskill 2.5.1 by Leonxlnx, https://github.com/Leonxlnx/taste-skill, MIT License (copy in `website/public/kit/LICENSE.txt`). Verbatim files, listed in `deployment/THIRD_PARTY_FILES.txt`: `website/public/kit/system.css`, `website/public/kit/system.js`, `website/public/kit/ui/base.css`, `website/public/kit/ui/cards.css`, `website/public/kit/ui/ui.js`, `website/public/kit/motion/motion.css`, `website/public/kit/motion/motion.js`, `website/public/kit/layout/layout.css`, `website/public/kit/layout/layout.js`, `website/public/kit/moments/moments.js`, `website/public/kit/moments/lib.js`, `website/public/kit/moments/pinned-chapters/moment.js`, `website/public/kit/moments/pinned-chapters/moment.css`.
- Instrument Serif and Instrument Sans by Rodrigo Fuenzalida and Jordan Egstad, https://github.com/Instrument/instrument-serif and https://github.com/Instrument/instrument-sans, SIL Open Font License 1.1, self-hosted through the @fontsource/instrument-serif and @fontsource-variable/instrument-sans packages (licence files ship in those packages). Licence confirmed with the /ui fonts.py licence check (verdict ACCEPT, OFL-1.1); the site uses the weight-axis Instrument Sans file.
- unslop by Damir Sokolovsky (https://heydamir.design/unslop), CC BY 4.0. Its nine-pass review method and token guidance were applied to the website; no unslop file is copied. The review is in `website/UNSLOP_REVIEW.md`.
- Vite, esbuild and TypeScript (MIT, MIT, Apache-2.0) are build tools only; esbuild minifies the built copies of the kit stylesheets in `website/dist/kit/` (the sources in `website/public/kit/` and every kit script stay verbatim).
