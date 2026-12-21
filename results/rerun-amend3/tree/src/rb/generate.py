"""Local generation with MLX, sampling at the paper's temperature 1.0 and top_p 1.0."""
import hashlib
import json
import time

from .prompts import EVAL_TEMPLATE

MAX_TOKENS = 512
TEMPERATURE = 1.0
TOP_P = 1.0


def item_seed(run_seed, row_id):
    """Per-row seed so each reply is reproducible whatever the row order."""
    return int(hashlib.sha256(f"{run_seed}:{row_id}".encode()).hexdigest()[:8], 16)


def build_prompt(tokenizer, row):
    user = EVAL_TEMPLATE.format(query=row["perturbed_query"], context=row["perturbed_context"])
    return tokenizer.apply_chat_template([{"role": "user", "content": user}], add_generation_prompt=True, tokenize=False)


def generate_rows(model_dir, rows, run_seed, out_path, progress_path=None):
    """Write one JSON line per row to out_path, which must not exist yet."""
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import generate
    from mlx_lm.sample_utils import make_sampler

    model, tokenizer = load(model_dir)
    sampler = make_sampler(temp=TEMPERATURE, top_p=TOP_P)
    with open(out_path, "x", encoding="utf-8") as out:
        for i, row in enumerate(rows):
            prompt = build_prompt(tokenizer, row)
            mx.random.seed(item_seed(run_seed, row["id"]))
            t0 = time.time()
            reply = generate(model, tokenizer, prompt=prompt, max_tokens=MAX_TOKENS, sampler=sampler, verbose=False)
            rec = {"id": row["id"], "run_seed": run_seed, "reply": reply.strip(),
                   "prompt_tokens": len(tokenizer.encode(prompt)), "seconds": round(time.time() - t0, 3)}
            out.write(json.dumps(rec) + "\n")
            out.flush()
            if progress_path:
                with open(progress_path, "a") as pf:
                    pf.write(json.dumps({"i": i, "id": row["id"], "t": time.time()}) + "\n")
    mx.clear_cache()
