"""Development-slice baseline (before the seal): 10 of 100 source questions, one sampling run per model.

Usage: run_dev.py <model_name> <mlx_dir relative to cache> [seed]
Writes results/dev/<model_name>-s<seed>-{replies,judged}.jsonl, a summary JSON and gzip receipts.
"""
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

from prt.integrity import run_with_receipt  # noqa: E402
from rb import data  # noqa: E402

CACHE = "../../cache"


def main():
    name, mlx_rel = sys.argv[1], sys.argv[2]
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    out = os.path.join(PKG, "results", "dev")
    os.makedirs(out, exist_ok=True)
    ids = os.path.join(out, "dev-ids.txt")
    dev, _ = data.split(data.load_rows())
    if not os.path.exists(ids):
        with open(ids, "x") as f:
            f.write("\n".join(r["id"] for r in dev) + "\n")
    with open(ids) as f:
        if [ln.strip() for ln in f if ln.strip()] != [r["id"] for r in dev]:
            sys.exit("dev-ids.txt does not match the development-slice rule")
    py = sys.executable
    env = dict(os.environ, PYTHONPATH=os.path.join(PKG, "src"))
    tag = f"{name}-s{seed}"
    steps = [
        ("generate", [py, "-m", "rb.cli", "generate", "--model-dir", os.path.join(CACHE, mlx_rel), "--ids", ids,
                      "--seed", str(seed), "--out", f"{out}/{tag}-replies.jsonl", "--progress", f"{out}/{tag}-progress.jsonl"]),
        ("judge", [py, "-m", "rb.cli", "judge", "--replies", f"{out}/{tag}-replies.jsonl", "--out", f"{out}/{tag}-judged.jsonl"]),
        ("summarize", [py, "-m", "rb.cli", "summarize", "--judged", f"{out}/{tag}-judged.jsonl", "--ids", ids,
                       "--out", f"{out}/{tag}-summary.json"]),
    ]
    for step, cmd in steps:
        rec = run_with_receipt(cmd, f"{out}/receipts/{tag}-{step}.json.gz", cwd=PKG, timeout=6 * 3600, env=env)
        print(step, "rc", rec["returncode"], "seconds", rec["seconds"], flush=True)
        if rec["returncode"] != 0:
            print(rec["stderr"][-3000:])
            sys.exit(1)
    print(rec["stdout"])


if __name__ == "__main__":
    main()
