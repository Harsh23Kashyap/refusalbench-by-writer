"""Detached driver for the sealed extension (tier 1 and the primary analysis). Not part of the seal; it only
sequences sealed commands through prt heavy and records what happened.

Order: fetch OLMo-2-1124-7B-DPO (prt heavy, 16 GB declared for the 4-bit conversion), then
scripts/run_sealed.py 1 (prt heavy, 8 GB declared), then scripts/analyze.py (light, run directly),
then results/extension-run.json. Every step appends to results/sealed/launcher.jsonl.
"""
import datetime
import glob
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = "../../toolkit"
CACHE = "../../cache"
sys.path.insert(0, TOOLKIT)
from prt.integrity import append_progress, check_seal, run_with_receipt  # noqa: E402

PY = os.path.join(PKG, "environment", ".venv", "bin", "python")
OUT = os.path.join(PKG, "results", "sealed")
LOG = os.path.join(OUT, "launcher.jsonl")
MLX_7B = os.path.join(CACHE, "models", "allenai-OLMo-2-1124-7B-DPO-e34ea60-mlx-q4")
FETCH = [PY, os.path.join(PKG, "scripts", "fetch_models.py"), "allenai/OLMo-2-1124-7B-DPO",
         "e34ea60adff2e575f4fe7569eaffd1b28509b6fd", "allenai-OLMo-2-1124-7B-DPO-e34ea60", "--q4"]
TIER1 = [PY, os.path.join(PKG, "scripts", "run_sealed.py"), "1"]
ANALYZE = [PY, os.path.join(PKG, "scripts", "analyze.py")]


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def heavy(cmd, gb, receipt):
    env = dict(os.environ, PRT_HEAVY_GB=str(gb), HF_HUB_DISABLE_TELEMETRY="1")
    rec = run_with_receipt(["python3", "-m", "prt", "heavy", "--", *cmd], f"{OUT}/receipts/{receipt}.json.gz",
                           cwd=TOOLKIT, timeout=14 * 86400, env=env)
    return 1 if rec["returncode"] is None else rec["returncode"]


def log(step, **kw):
    append_progress(LOG, {"t": now(), "step": step, **kw})


def finish(started, rc, failed_step=None):
    rel = lambda p: os.path.relpath(p, PKG)  # noqa: E731
    outputs = sorted(rel(p) for p in glob.glob(f"{OUT}/olmo2-7b-dpo-s*-cohort-*.jsonl") + glob.glob(f"{OUT}/*.done")
                     + glob.glob(f"{OUT}/jobs.jsonl") + glob.glob(os.path.join(PKG, "results", "extension", "*.json")))
    rec = {"ran": True, "command": "scripts/launch_extension.py: " + " ; ".join(" ".join(c) for c in (FETCH, TIER1, ANALYZE)),
           "started": started, "finished": now(), "exit_code": rc, "outputs": outputs,
           "receipts": len(glob.glob(f"{OUT}/receipts/*.json.gz"))}
    if failed_step:
        rec["failure_kept"] = {"step": failed_step, "log": rel(LOG)}
    with open(os.path.join(PKG, "results", "extension-run.json"), "x") as f:
        json.dump(rec, f, indent=1)
    log("finished", rc=rc)
    return rc


def main():
    os.makedirs(os.path.join(OUT, "receipts"), exist_ok=True)
    started = now()
    changed = check_seal(PKG)
    log("seal", changed=changed)
    if changed:
        return finish(started, 2, "seal")
    if not os.path.isdir(MLX_7B):
        log("fetch-start")
        rc = heavy(FETCH, 16, "launcher-fetch-7b-dpo")
        log("fetch-end", rc=rc)
        if rc != 0 or not os.path.isdir(MLX_7B):
            return finish(started, rc or 1, "fetch")
    log("tier1-start")
    rc = heavy(TIER1, 8, "launcher-tier1")
    log("tier1-end", rc=rc)
    if rc != 0:
        return finish(started, rc, "tier1")
    rec = run_with_receipt(ANALYZE, f"{OUT}/receipts/analyze.json.gz", cwd=PKG, timeout=6 * 3600)
    log("analyze-end", rc=rec["returncode"], stdout=rec["stdout"][-2000:])
    return finish(started, rec["returncode"], None if rec["returncode"] == 0 else "analyze")


if __name__ == "__main__":
    sys.exit(main())
