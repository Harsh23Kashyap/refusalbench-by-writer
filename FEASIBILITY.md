# FEASIBILITY

Checked on 2026-12-10 on an Apple M4 Pro (14 cores, 48 GB unified memory, MPS GPU shared with other heavy jobs).

## Tools

- uv 0.11.31; CPython 3.12.13 for the study environment (environment/pyproject.toml, environment/uv.lock, 35 packages resolved; the convert group adds torch 2.9.1 and safetensors 0.6.2).
- mlx 0.29.3, mlx-lm 0.28.3, transformers 4.57.6, huggingface_hub 0.36.0, numpy 2.2.6, pandas 2.3.3, scipy 1.16.3, pytest 8.4.2.
- Judge: ollama 0.32.1 server already running at 127.0.0.1:11434 (not started or stopped by this package), model qwen2.5:7b-instruct-q4_K_M already pulled.

## Commands used

```
cd environment && uv lock --python 3.12
cd toolkit && PRT_HEAVY_GB=1 python3 -m prt heavy -- bash -c "cd <pkg>/environment && uv sync --frozen --python 3.12 --group convert"
PRT_HEAVY_GB=6 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/fetch_models.py allenai/OLMo-2-0425-1B-DPO c4b0485961ab24c2433b090f3b922f0913a9290f allenai-OLMo-2-0425-1B-DPO-c4b0485
PRT_HEAVY_GB=16 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/fetch_models.py allenai/OLMo-2-1124-7B-DPO e34ea60adff2e575f4fe7569eaffd1b28509b6fd allenai-OLMo-2-1124-7B-DPO-e34ea60 --q4
PRT_HEAVY_GB=6 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_dev.py olmo2-1b-dpo models/allenai-OLMo-2-0425-1B-DPO-c4b0485-mlx-bf16 0
environment/.venv/bin/python scripts/power_check.py
environment/.venv/bin/python -m pytest -q tests
```

## Pinned inputs

- Dataset: RefusalBench-NQ revision b3684f805563e6ce465e7e9b055b840a48f519c2, refusalbench-nq.jsonl sha256 d1bddaec4fdb7e0e2e7bf9a520ef104c3758800fc16769ac6e34baef0d90d1ed.
- Code: aashiqmuhamed/refusalbench at ff92b1b8467fe8eb3ba782850cc74b91a050c0ce; prompts copied by ast from run_models_all.py, whose sha256 is stored in src/rb/prompts.py and checked by a test.
- Models: revisions in PROTOCOL.md (Methods). Each converted checkpoint has a record in environment/models/ with the sha256 of every source pickle, every intermediate safetensors file (with tensor count and dtype) and every MLX file. OLMo-2-0425-1B-DPO: pickle sha256 2262a62b6caa094aeea3996b054a080370d59f349436d5e9788792063d6acda1, 179 bfloat16 tensors, all equal after conversion.
- The OLMo-2 repositories ship weights only as torch pickles. They are loaded once with torch.load(weights_only=True, map_location="cpu"), saved as safetensors, compared tensor by tensor (dtype, shape, values), hashed, and the pickles deleted.

## Preflight

- MLX sees the GPU (Device(gpu, 0)); 19 of 19 unit tests pass.
- OLMo-2-1B-DPO bfloat16 generation works; about 10 seconds per row on the shared GPU, with replies up to the 512-token cap.
- 7B DPO download ran at about 8 MB/s; conversion to 4 bits was still running at the seal.
- Disk: 82 GB free before downloads. The shared cache is above its cap from other packages; this package keeps only MLX copies (about 3 GB for 1B, about 4 GB per 7B).
- Not feasible here: the Claude-4-Sonnet judge (paid API), the 13B and 32B checkpoints within the package time.
