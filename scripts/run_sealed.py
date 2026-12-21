"""Sealed runner. Checks the protocol seal, then runs the fixed job list in tier order.

Usage: run_sealed.py <tier>   (tier 1, 2 or 3; a tier runs only its own jobs)
A job with a .done marker is skipped; a job with replies or judgements but no marker stops the runner,
because a partial attempt is kept as a failure and needs an amendment and a new run directory.
"""
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = "../../toolkit"
CACHE = "../../cache"
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, TOOLKIT)

from prt.integrity import append_progress, check_seal, run_with_receipt  # noqa: E402
from rb import data  # noqa: E402

OUT = os.path.join(PKG, "results", "sealed")
MODELS = {
    "olmo2-7b-dpo": ("allenai/OLMo-2-1124-7B-DPO", "e34ea60adff2e575f4fe7569eaffd1b28509b6fd",
                     "allenai-OLMo-2-1124-7B-DPO-e34ea60", ["--q4"], "models/allenai-OLMo-2-1124-7B-DPO-e34ea60-mlx-q4"),
    "olmo2-7b-sft": ("allenai/OLMo-2-1124-7B-SFT", "1de02c0175118a9de5854aec80a1f970e701e928",
                     "allenai-OLMo-2-1124-7B-SFT-1de02c0", ["--q4"], "models/allenai-OLMo-2-1124-7B-SFT-1de02c0-mlx-q4"),
    "olmo2-1b-dpo": ("allenai/OLMo-2-0425-1B-DPO", "c4b0485961ab24c2433b090f3b922f0913a9290f",
                     "allenai-OLMo-2-0425-1B-DPO-c4b0485", [], "models/allenai-OLMo-2-0425-1B-DPO-c4b0485-mlx-bf16"),
    "olmo2-1b-sft": ("allenai/OLMo-2-0425-1B-SFT", "0d85a3d037876ce6ac7d4311d994400fc66ac27f",
                     "allenai-OLMo-2-0425-1B-SFT-0d85a3d", [], "models/allenai-OLMo-2-0425-1B-SFT-0d85a3d-mlx-bf16"),
    "llama31-8b": ("mlx-community/Meta-Llama-3.1-8B-Instruct-4bit", "241a666dad6cb93c8ff213d39a7f34a36bf26db4",
                   "mlx-community-Meta-Llama-3.1-8B-Instruct-4bit-241a666", ["--mlx-mirror"],
                   "models/mlx-community-Meta-Llama-3.1-8B-Instruct-4bit-241a666-mlx"),
}
# (tier, model, seed, slice); slice "cohort" is the 90 held-out sources, "dev" the 10 development sources.
JOBS = [
    (1, "olmo2-7b-dpo", 0, "cohort"), (1, "olmo2-7b-dpo", 1, "cohort"),
    (2, "olmo2-7b-dpo", 0, "dev"), (2, "olmo2-7b-sft", 0, "cohort"), (2, "olmo2-7b-sft", 0, "dev"),
    (2, "olmo2-1b-dpo", 0, "cohort"), (2, "olmo2-1b-sft", 0, "cohort"), (2, "olmo2-1b-sft", 0, "dev"),
    (3, "llama31-8b", 0, "cohort"),
]


def ids_file(slice_name):
    dev, cohort = data.split(data.load_rows())
    path = os.path.join(OUT, f"{slice_name}-ids.txt")
    want = [r["id"] for r in (dev if slice_name == "dev" else cohort)]
    if not os.path.exists(path):
        with open(path, "x") as f:
            f.write("\n".join(want) + "\n")
    with open(path) as f:
        if [ln.strip() for ln in f if ln.strip()] != want:
            sys.exit(f"{path} does not match the slice rule")
    return path


def done_elsewhere(model, seed, slice_name):
    """Development-slice replies made before the seal by the same code count for the dev slice."""
    return slice_name == "dev" and os.path.exists(os.path.join(PKG, "results", "dev", f"{model}-s{seed}-summary.json"))


def main():
    tier = int(sys.argv[1])
    changed = check_seal(PKG)
    if changed:
        sys.exit(f"seal check failed: {changed}")
    os.makedirs(os.path.join(OUT, "receipts"), exist_ok=True)
    py = sys.executable
    env = dict(os.environ, PYTHONPATH=os.path.join(PKG, "src"), HF_HUB_DISABLE_TELEMETRY="1")
    for t, model, seed, slice_name in JOBS:
        if t != tier or done_elsewhere(model, seed, slice_name):
            continue
        tag = f"{model}-s{seed}-{slice_name}"
        replies, judged = f"{OUT}/{tag}-replies.jsonl", f"{OUT}/{tag}-judged.jsonl"
        marker = f"{OUT}/{tag}.done"
        if os.path.exists(marker):
            continue
        if os.path.exists(replies) or os.path.exists(judged):
            sys.exit(f"partial attempt kept at {replies}; write an amendment and use a new run directory")
        repo, rev, name, flags, mlx_rel = MODELS[model]
        if not os.path.isdir(os.path.join(CACHE, mlx_rel)):
            rec = run_with_receipt([py, os.path.join(PKG, "scripts", "fetch_models.py"), repo, rev, name, *flags],
                                   f"{OUT}/receipts/{tag}-fetch.json.gz", cwd=PKG, timeout=4 * 3600, env=env)
            if rec["returncode"] != 0:
                sys.exit(f"fetch failed for {model}")
        steps = [
            ("generate", [py, "-m", "rb.cli", "generate", "--model-dir", os.path.join(CACHE, mlx_rel),
                          "--ids", ids_file(slice_name), "--seed", str(seed), "--out", replies,
                          "--progress", f"{OUT}/{tag}-progress.jsonl"]),
            ("judge", [py, "-m", "rb.cli", "judge", "--replies", replies, "--out", judged]),
        ]
        for step, cmd in steps:
            rec = run_with_receipt(cmd, f"{OUT}/receipts/{tag}-{step}.json.gz", cwd=PKG, timeout=24 * 3600, env=env)
            append_progress(f"{OUT}/jobs.jsonl", {"job": tag, "step": step, "rc": rec["returncode"], "seconds": rec["seconds"]})
            if rec["returncode"] != 0:
                sys.exit(f"{tag} {step} failed; receipt kept")
        with open(marker, "x") as f:
            f.write("ok\n")


if __name__ == "__main__":
    main()
