# Environment

Fresh Apple silicon Mac with uv installed:

```
cd environment
uv sync --frozen --python 3.12 --group convert
cd ..
environment/.venv/bin/python -m pytest -q tests
```

Data: download refusalbench-nq.jsonl from https://huggingface.co/datasets/aashiqmuhamed/RefusalBench-NQ at revision b3684f805563e6ce465e7e9b055b840a48f519c2 and set its path in src/rb/data.py (DATA_PATH); the loader checks the sha256.

Models: scripts/fetch_models.py <repo> <revision> <name> [--q4 | --mlx-mirror] downloads one checkpoint at a pinned revision, converts torch pickles to safetensors with weights_only loading, checks every tensor, builds the MLX copy and writes environment/models/<name>.json with all hashes. Weights stay outside the package in the shared cache.

Judge: an ollama server on 127.0.0.1:11434 with qwen2.5:7b-instruct-q4_K_M pulled.

Runs: scripts/run_dev.py (development slice, before the seal), scripts/run_sealed.py <tier> (checks results/freeze.json first), scripts/analyze.py.
