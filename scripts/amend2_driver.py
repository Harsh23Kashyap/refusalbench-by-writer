"""AMENDMENT-2 detached driver: the 7B DPO development slice, then the second judge, then the after-analysis.

Order (one local-model job at a time, each inside prt heavy with its own gzip receipt):
1. OLMo-2-1124-7B-DPO, run seed 0, the 159 development-slice rows, with the sealed entry point rb.cli generate,
   part by part: only ids without a complete reply line in an earlier part are generated.
2. The sealed first judge (rb.cli judge, qwen2.5:7b-instruct) on the assembled development replies, part by part.
3. scripts/rejudge_amend2.py for cohort runs 0 and 1 and the development slice.
4. scripts/analyze_amend2.py after (light, run directly), then results/amend-2/extension-run.json.
Rerunning this script after any interruption continues from the files on disk and never regenerates a complete row.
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
from rb import data  # noqa: E402

PY = os.path.join(PKG, "environment", ".venv", "bin", "python")
A1 = os.path.join(PKG, "results", "amend-1")
RUN = os.path.join(PKG, "results", "amend-2")
LOG = os.path.join(RUN, "launcher.jsonl")
MODEL_DIR = os.path.join(CACHE, "models", "allenai-OLMo-2-1124-7B-DPO-e34ea60-mlx-q4")
TAG = "olmo2-7b-dpo-s0-dev"
RETRIES = 6
ENV = dict(os.environ, PYTHONPATH=os.path.join(PKG, "src"), HF_HUB_DISABLE_TELEMETRY="1")


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def log(step, **kw):
    append_progress(LOG, {"t": now(), "step": step, **kw})


def complete_lines(path):
    got = {}
    if os.path.exists(path):
        with open(path, "rb") as f:
            for raw in f:
                if not raw.endswith(b"\n"):
                    continue
                try:
                    rec = json.loads(raw)
                except ValueError:
                    continue
                got.setdefault(rec["id"], raw.decode("utf-8"))
    return got


def part_no(path):
    return int(path.rsplit("-part", 1)[1].split("-")[0])


def parts(kind):
    return sorted(glob.glob(f"{RUN}/{TAG}-part*-{kind}.jsonl"), key=part_no)


def next_part():
    return max([part_no(p) for p in glob.glob(f"{RUN}/{TAG}-part*-*")], default=0) + 1


def heavy(cmd, gb, receipt):
    rec = run_with_receipt(["python3", "-m", "prt", "heavy", "--", *cmd], receipt, cwd=TOOLKIT,
                           timeout=3 * 86400, env=dict(ENV, PRT_HEAVY_GB=str(gb)))
    return 1 if rec["returncode"] is None else rec["returncode"]


def dev_ids():
    path = f"{RUN}/dev-ids.txt"
    want = [r["id"] for r in data.split(data.load_rows())[0]]
    with open(os.path.join(PKG, "results", "dev", "dev-ids.txt")) as f:
        if [ln.strip() for ln in f if ln.strip()] != want:
            sys.exit("results/dev/dev-ids.txt does not match the development-slice rule")
    if not os.path.exists(path):
        with open_new(path) as f:
            f.write("\n".join(want) + "\n")
    return want


def generate(ids):
    while True:
        have = {}
        for p in parts("replies"):
            for k, v in complete_lines(p).items():
                have.setdefault(k, (p, v))
        missing = [i for i in ids if i not in have]
        if not missing:
            return have
        k = next_part()
        ids_path = f"{RUN}/{TAG}-part{k}-ids.txt"
        with open_new(ids_path) as f:
            f.write("\n".join(missing) + "\n")
        log("generate-start", part=k, rows=len(missing), have=len(have))
        rc = heavy([PY, "-m", "rb.cli", "generate", "--model-dir", MODEL_DIR, "--ids", ids_path, "--seed", "0",
                    "--out", f"{RUN}/{TAG}-part{k}-replies.jsonl", "--progress", f"{RUN}/{TAG}-part{k}-progress.jsonl"],
                   8, f"{RUN}/receipts/{TAG}-part{k}-generate.json.gz")
        log("generate-end", part=k, rc=rc)
        if rc != 0:
            return None


def assemble(ids, have):
    out = f"{RUN}/{TAG}-replies.jsonl"
    if {json.loads(have[i][1])["run_seed"] for i in ids} != {0}:
        sys.exit("run seeds other than 0 in the development replies")
    if not os.path.exists(out):
        with open_new(out) as f:
            for i in ids:
                f.write(have[i][1])
        src = {}
        for i in ids:
            r = os.path.relpath(have[i][0], PKG)
            src[r] = src.get(r, 0) + 1
        with open_new(f"{RUN}/{TAG}-assembly.json") as f:
            json.dump({"rows": len(ids), "rows_by_source_file": src,
                       "source_sha256": {s: sha256_file(os.path.join(PKG, s)) for s in src},
                       "replies_sha256": sha256_file(out)}, f, indent=1)
        log("assembled", rows_by_source_file=src)
    return out


def judge(replies_path, ids):
    out = f"{RUN}/{TAG}-judged.jsonl"
    failures = 0
    while not os.path.exists(out):
        have = {}
        for p in parts("judged"):
            for k, v in complete_lines(p).items():
                have.setdefault(k, v)
        missing = [i for i in ids if i not in have]
        if not missing:
            with open_new(out) as f:
                for i in ids:
                    f.write(have[i])
            log("judged", rows=len(ids))
            break
        reps = complete_lines(replies_path)
        k = next_part()
        inp = f"{RUN}/{TAG}-part{k}-judgeinput.jsonl"
        with open_new(inp) as f:
            for i in missing:
                f.write(reps[i])
        log("judge-start", part=k, rows=len(missing))
        rc = heavy([PY, "-m", "rb.cli", "judge", "--replies", inp, "--out", f"{RUN}/{TAG}-part{k}-judged.jsonl"],
                   6, f"{RUN}/receipts/{TAG}-part{k}-judge.json.gz")
        log("judge-end", part=k, rc=rc)
        if rc != 0:
            failures += 1
            if failures > RETRIES:
                return None
            time.sleep(600)
    return out


def rejudge(tag, replies, judged):
    for attempt in range(RETRIES + 1):
        n = len(glob.glob(f"{RUN}/receipts/rejudge-{tag}-*.json.gz")) + 1
        log("rejudge-start", job=tag, attempt=n)
        rc = heavy([PY, os.path.join(PKG, "scripts", "rejudge_amend2.py"), tag, replies, judged], 8,
                   f"{RUN}/receipts/rejudge-{tag}-{n}.json.gz")
        log("rejudge-end", job=tag, attempt=n, rc=rc)
        if rc == 0:
            return True
        time.sleep(600)
    return False


def finish(started, rc, failed):
    rel = lambda p: os.path.relpath(p, PKG)  # noqa: E731
    outputs = sorted(rel(p) for p in glob.glob(f"{RUN}/*.json*") + glob.glob(f"{RUN}/*.txt")
                     + glob.glob(f"{RUN}/rejudge/*.jsonl") if not p.endswith("extension-run.json"))
    rec = {"ran": True, "amendment": "AMENDMENT-2.md",
           "command": "cd " + PKG + " && environment/.venv/bin/python scripts/amend2_driver.py",
           "started": started, "finished": now(), "exit_code": rc, "outputs": outputs,
           "receipts": len(glob.glob(f"{RUN}/receipts/*.json.gz"))}
    if failed:
        rec["failure_kept"] = {"steps": failed, "log": rel(LOG)}
    with open_new(f"{RUN}/extension-run.json") as f:
        json.dump(rec, f, indent=1)
    log("finished", rc=rc, failed=failed)
    return rc


def main():
    os.makedirs(f"{RUN}/receipts", exist_ok=True)
    started = now()
    changed = (check_seal(PKG) + check_seal(PKG, "results/amend-1/freeze.json")
               + check_seal(PKG, "results/amend-2/freeze.json"))
    log("seal", changed=changed)
    if changed:
        return finish(started, 2, ["seal"])
    failed = []
    ids = dev_ids()
    have = generate(ids)
    dev_judged = None
    if have is None:
        failed.append("dev generate")
    else:
        dev_judged = judge(assemble(ids, have), ids)
        if dev_judged is None:
            failed.append("dev judge")
    jobs = [(f"olmo2-7b-dpo-s{s}-cohort", f"{A1}/olmo2-7b-dpo-s{s}-cohort-replies.jsonl",
             f"{A1}/olmo2-7b-dpo-s{s}-cohort-judged.jsonl") for s in (0, 1)]
    if dev_judged:
        jobs.append((TAG, f"{RUN}/{TAG}-replies.jsonl", dev_judged))
    for tag, rep, jud in jobs:
        if not rejudge(tag, rep, jud):
            failed.append(f"rejudge {tag}")
    rec = run_with_receipt([PY, os.path.join(PKG, "scripts", "analyze_amend2.py"), "after"],
                           f"{RUN}/receipts/analyze-after.json.gz", cwd=PKG, timeout=6 * 3600, env=ENV)
    log("analyze-after-end", rc=rec["returncode"], stdout=rec["stdout"][-2000:], stderr=rec["stderr"][-2000:])
    if rec["returncode"] != 0:
        failed.append("analyze after")
    return finish(started, 1 if failed else 0, failed)


if __name__ == "__main__":
    sys.exit(main())
