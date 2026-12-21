"""AMENDMENT-1 resume launcher for tier 1 (OLMo-2-1124-7B-DPO sampling runs 0 and 1 on the cohort).

Detached driver. It never edits or regenerates a finished row: for each job it collects every complete reply
line from the sealed first attempt (results/sealed/<tag>-replies.jsonl, read only) and from earlier resume parts
(results/amend-1/<tag>-part<k>-replies.jsonl), then generates only the missing cohort ids into a new part file
through the sealed entry point `rb.cli generate`, inside `prt heavy`. Per-row seeds depend only on the run seed and
the row id (src/rb/generate.py item_seed), so a resumed row gets the seed it would have had in one pass.
When all 1,441 ids exist, it writes <tag>-replies.jsonl (cohort id order, first complete line per id) and judges it
with the sealed `rb.cli judge`, also part by part so a judge interruption resumes the same way.
Then scripts/analyze_amend1.py (the sealed analyze.py reading this run directory), then results/extension-run.json.
Rerunning this script after any interruption continues from the files on disk.
"""
import datetime
import glob
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = "../../toolkit"
CACHE = "../../cache"
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, TOOLKIT)
from prt.integrity import append_progress, check_seal, open_new, run_with_receipt, sha256_file  # noqa: E402

PY = os.path.join(PKG, "environment", ".venv", "bin", "python")
SEALED = os.path.join(PKG, "results", "sealed")
RUN = os.path.join(PKG, "results", "amend-1")
LOG = os.path.join(RUN, "launcher.jsonl")
MODEL_DIR = os.path.join(CACHE, "models", "allenai-OLMo-2-1124-7B-DPO-e34ea60-mlx-q4")
COHORT_IDS = os.path.join(SEALED, "cohort-ids.txt")
JOBS = [("olmo2-7b-dpo", 0), ("olmo2-7b-dpo", 1)]
JUDGE_RETRIES = 6
ENV = dict(os.environ, PYTHONPATH=os.path.join(PKG, "src"), HF_HUB_DISABLE_TELEMETRY="1")


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def log(step, **kw):
    append_progress(LOG, {"t": now(), "step": step, **kw})


def complete_lines(path, key="id"):
    """Complete JSON lines of a file, keyed by id; a cut final line (crash mid-write) is skipped, not repaired."""
    got = {}
    if not os.path.exists(path):
        return got
    with open(path, "rb") as f:
        for raw in f:
            if not raw.endswith(b"\n"):
                continue
            try:
                rec = json.loads(raw)
            except ValueError:
                continue
            got.setdefault(rec[key], raw.decode("utf-8"))
    return got


def parts(tag, kind):
    return sorted(glob.glob(f"{RUN}/{tag}-part*-{kind}.jsonl"), key=lambda p: int(p.rsplit("-part", 1)[1].split("-")[0]))


def next_part(tag):
    used = [int(p.rsplit("-part", 1)[1].split("-")[0]) for p in glob.glob(f"{RUN}/{tag}-part*-*")]
    return max(used, default=0) + 1


def heavy(cmd, gb, receipt):
    env = dict(ENV, PRT_HEAVY_GB=str(gb))
    rec = run_with_receipt(["python3", "-m", "prt", "heavy", "--", *cmd], receipt, cwd=TOOLKIT,
                           timeout=3 * 86400, env=env)
    return 1 if rec["returncode"] is None else rec["returncode"]


def generate_job(tag, seed, ids):
    while True:
        have = {}
        for src in [f"{SEALED}/{tag}-replies.jsonl", *parts(tag, "replies")]:
            for k, v in complete_lines(src).items():
                have.setdefault(k, (src, v))
        missing = [i for i in ids if i not in have]
        if not missing:
            return have
        k = next_part(tag)
        ids_path = f"{RUN}/{tag}-part{k}-ids.txt"
        with open_new(ids_path) as f:
            f.write("\n".join(missing) + "\n")
        log("generate-start", job=tag, part=k, rows=len(missing), have=len(have))
        rc = heavy([PY, "-m", "rb.cli", "generate", "--model-dir", MODEL_DIR, "--ids", ids_path, "--seed", str(seed),
                    "--out", f"{RUN}/{tag}-part{k}-replies.jsonl", "--progress", f"{RUN}/{tag}-part{k}-progress.jsonl"],
                   8, f"{RUN}/receipts/{tag}-part{k}-generate.json.gz")
        log("generate-end", job=tag, part=k, rc=rc)
        if rc != 0:
            return None


def assemble(tag, ids, have):
    out = f"{RUN}/{tag}-replies.jsonl"
    seeds = {json.loads(have[i][1])["run_seed"] for i in ids}
    if seeds != {int(tag.split("-s")[1].split("-")[0])}:
        sys.exit(f"{tag}: run seeds {seeds} in the collected replies")
    if not os.path.exists(out):
        with open_new(out) as f:
            for i in ids:
                f.write(have[i][1])
        sources = {}
        for i in ids:
            sources[os.path.relpath(have[i][0], PKG)] = sources.get(os.path.relpath(have[i][0], PKG), 0) + 1
        with open_new(f"{RUN}/{tag}-assembly.json") as f:
            json.dump({"rows": len(ids), "rows_by_source_file": sources,
                       "source_sha256": {s: sha256_file(os.path.join(PKG, s)) for s in sources},
                       "replies_sha256": sha256_file(out)}, f, indent=1)
        log("assembled", job=tag, rows_by_source_file=sources)
    return out


def judge_job(tag, replies_path, ids):
    out = f"{RUN}/{tag}-judged.jsonl"
    failures = 0
    while not os.path.exists(out):
        have = {}
        for src in parts(tag, "judged"):
            for k, v in complete_lines(src).items():
                have.setdefault(k, v)
        missing = [i for i in ids if i not in have]
        if not missing:
            with open_new(out) as f:
                for i in ids:
                    f.write(have[i])
            log("judged", job=tag, rows=len(ids))
            break
        reps = complete_lines(replies_path)
        k = next_part(tag)
        inp = f"{RUN}/{tag}-part{k}-judgeinput.jsonl"
        with open_new(inp) as f:
            for i in missing:
                f.write(reps[i])
        log("judge-start", job=tag, part=k, rows=len(missing))
        rc = heavy([PY, "-m", "rb.cli", "judge", "--replies", inp, "--out", f"{RUN}/{tag}-part{k}-judged.jsonl"],
                   6, f"{RUN}/receipts/{tag}-part{k}-judge.json.gz")
        log("judge-end", job=tag, part=k, rc=rc)
        if rc != 0:
            # PROTOCOL Failure handling: an unavailable judge server means wait and retry into a new output file
            failures += 1
            if failures > JUDGE_RETRIES:
                return None
            time.sleep(600)
    return out


def finish(started, rc, failed_step=None):
    rel = lambda p: os.path.relpath(p, PKG)  # noqa: E731
    outputs = sorted(set(rel(p) for p in glob.glob(f"{SEALED}/olmo2-7b-dpo-s*-cohort-*.jsonl") + glob.glob(f"{RUN}/*.jsonl")
                         + glob.glob(f"{RUN}/*.json") + glob.glob(os.path.join(PKG, "results", "extension", "*.json"))))
    receipts = glob.glob(f"{SEALED}/receipts/*.json.gz") + glob.glob(f"{RUN}/receipts/*.json.gz")
    rec = {"ran": True, "amendment": "AMENDMENT-1.md",
           "command": "cd " + PKG + " && environment/.venv/bin/python scripts/resume_amend1.py",
           "started": started, "finished": now(), "exit_code": rc, "outputs": outputs, "receipts": len(receipts),
           "first_attempt": {"launcher": "scripts/launch_extension.py", "started": "2026-12-10T11:47:50+05:30",
                             "stopped": "laptop reboot about 2026-12-10T20:38+05:30, no exit record",
                             "log": "results/sealed/launcher.jsonl"}}
    if failed_step:
        rec["failure_kept"] = {"step": failed_step, "log": rel(LOG)}
    with open_new(os.path.join(PKG, "results", "extension-run.json")) as f:
        json.dump(rec, f, indent=1)
    log("finished", rc=rc)
    return rc


def main():
    os.makedirs(os.path.join(RUN, "receipts"), exist_ok=True)
    started = now()
    changed = check_seal(PKG) + check_seal(PKG, "results/amend-1/freeze.json")
    log("seal", changed=changed)
    if changed:
        return finish(started, 2, "seal")
    with open(COHORT_IDS) as f:
        ids = [ln.strip() for ln in f if ln.strip()]
    for model, seed in JOBS:
        tag = f"{model}-s{seed}-cohort"
        have = generate_job(tag, seed, ids)
        if have is None:
            return finish(started, 1, f"{tag} generate")
        if judge_job(tag, assemble(tag, ids, have), ids) is None:
            return finish(started, 1, f"{tag} judge")
    rec = run_with_receipt([PY, os.path.join(PKG, "scripts", "analyze_amend1.py")], f"{RUN}/receipts/analyze.json.gz",
                           cwd=PKG, timeout=6 * 3600, env=ENV)
    log("analyze-end", rc=rec["returncode"], stdout=rec["stdout"][-2000:])
    return finish(started, rec["returncode"], None if rec["returncode"] == 0 else "analyze")


if __name__ == "__main__":
    sys.exit(main())
