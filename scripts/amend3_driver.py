"""AMENDMENT-3 detached driver: tier 3, Llama-3.1-8B-Instruct 4-bit, run seed 0, on the 1,441 cohort rows.

Order (one local-model job at a time, each inside prt heavy with its own gzip receipt in results/amend-3/receipts/):
0. Download the pinned ungated MLX mirror with the sealed scripts/fetch_models.py --mlx-mirror, if not present.
1. Phase U, the 956 unanswerable cohort rows: rb.cli generate part by part (only ids without a complete reply line
   are generated), the sealed first judge rb.cli judge part by part, scripts/rejudge_amend3.py (gemma2), then
   scripts/analyze_amend3.py primary (light, run directly).
2. Phase A, the 485 answerable cohort rows, the same three model steps, then analyze_amend3.py after.
3. results/amend-3/extension-run.json, with any failed step kept.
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
RUN = os.path.join(PKG, "results", "amend-3")
LOG = os.path.join(RUN, "launcher.jsonl")
REPO, REV = "mlx-community/Meta-Llama-3.1-8B-Instruct-4bit", "241a666dad6cb93c8ff213d39a7f34a36bf26db4"
NAME = "mlx-community-Meta-Llama-3.1-8B-Instruct-4bit-241a666"
MODEL_DIR = os.path.join(CACHE, "models", f"{NAME}-mlx")
RETRIES = 6
ENV = dict(os.environ, PYTHONPATH=os.path.join(PKG, "src"), HF_HUB_DISABLE_TELEMETRY="1")
SEALS = ["results/freeze.json", "results/amend-1/freeze.json", "results/amend-2/freeze.json",
         "results/amend-3/freeze.json"]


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


def parts(tag, kind):
    return sorted(glob.glob(f"{RUN}/{tag}-part*-{kind}.jsonl"), key=part_no)


def next_part(tag):
    return max([part_no(p) for p in glob.glob(f"{RUN}/{tag}-part*-*")], default=0) + 1


def heavy(cmd, gb, receipt, cwd=TOOLKIT):
    rec = run_with_receipt(["python3", "-m", "prt", "heavy", "--", *cmd], receipt, cwd=cwd,
                           timeout=3 * 86400, env=dict(ENV, PRT_HEAVY_GB=str(gb)))
    return 1 if rec["returncode"] is None else rec["returncode"]


def fetch():
    if os.path.isfile(os.path.join(MODEL_DIR, "model.safetensors")):
        return True
    for attempt in range(1, 4):
        log("fetch-start", attempt=attempt)
        rc = heavy([PY, os.path.join(PKG, "scripts", "fetch_models.py"), REPO, REV, NAME, "--mlx-mirror"], 2,
                   f"{RUN}/receipts/fetch-{attempt}.json.gz")
        log("fetch-end", attempt=attempt, rc=rc)
        if rc == 0 and os.path.isfile(os.path.join(MODEL_DIR, "model.safetensors")):
            return True
        time.sleep(300)
    return False


def cohort_ids(unanswerable):
    _, cohort = data.split(data.load_rows())
    with open(os.path.join(PKG, "results", "sealed", "cohort-ids.txt")) as f:
        if [ln.strip() for ln in f if ln.strip()] != [r["id"] for r in cohort]:
            sys.exit("results/sealed/cohort-ids.txt does not match the cohort rule")
    return [r["id"] for r in cohort if (r["expected_rag_behavior"] != data.ANSWER) == unanswerable]


def generate(tag, ids):
    failures = 0
    while True:
        have = {}
        for p in parts(tag, "replies"):
            for k, v in complete_lines(p).items():
                have.setdefault(k, (p, v))
        missing = [i for i in ids if i not in have]
        if not missing:
            return have
        k = next_part(tag)
        ids_path = f"{RUN}/{tag}-part{k}-ids.txt"
        with open_new(ids_path) as f:
            f.write("\n".join(missing) + "\n")
        log("generate-start", job=tag, part=k, rows=len(missing), have=len(have))
        rc = heavy([PY, "-m", "rb.cli", "generate", "--model-dir", MODEL_DIR, "--ids", ids_path, "--seed", "0",
                    "--out", f"{RUN}/{tag}-part{k}-replies.jsonl", "--progress", f"{RUN}/{tag}-part{k}-progress.jsonl"],
                   8, f"{RUN}/receipts/{tag}-part{k}-generate.json.gz")
        log("generate-end", job=tag, part=k, rc=rc)
        if rc != 0:
            failures += 1
            if failures > RETRIES or not complete_lines(f"{RUN}/{tag}-part{k}-replies.jsonl"):
                return None
            time.sleep(300)


def assemble(tag, ids, have):
    out = f"{RUN}/{tag}-replies.jsonl"
    if {json.loads(have[i][1])["run_seed"] for i in ids} != {0}:
        sys.exit(f"run seeds other than 0 in {tag}")
    if not os.path.exists(out):
        with open_new(out) as f:
            for i in ids:
                f.write(have[i][1])
        src = {}
        for i in ids:
            r = os.path.relpath(have[i][0], PKG)
            src[r] = src.get(r, 0) + 1
        with open_new(f"{RUN}/{tag}-assembly.json") as f:
            json.dump({"rows": len(ids), "rows_by_source_file": src,
                       "source_sha256": {s: sha256_file(os.path.join(PKG, s)) for s in src},
                       "replies_sha256": sha256_file(out)}, f, indent=1)
        log("assembled", job=tag, rows_by_source_file=src)
    return out


def judge(tag, replies_path, ids):
    out = f"{RUN}/{tag}-judged.jsonl"
    failures = 0
    while not os.path.exists(out):
        have = {}
        for p in parts(tag, "judged"):
            for k, v in complete_lines(p).items():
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
            failures += 1
            if failures > RETRIES:
                return None
            time.sleep(600)
    return out


def rejudge(tag, replies, judged):
    for _ in range(RETRIES + 1):
        n = len(glob.glob(f"{RUN}/receipts/rejudge-{tag}-*.json.gz")) + 1
        log("rejudge-start", job=tag, attempt=n)
        rc = heavy([PY, os.path.join(PKG, "scripts", "rejudge_amend3.py"), tag, replies, judged], 8,
                   f"{RUN}/receipts/rejudge-{tag}-{n}.json.gz")
        log("rejudge-end", job=tag, attempt=n, rc=rc)
        if rc == 0:
            return True
        time.sleep(600)
    return False


def analyze(mode):
    path = f"{RUN}/analysis-{mode}.json"
    if os.path.exists(path):
        return True
    rec = run_with_receipt([PY, os.path.join(PKG, "scripts", "analyze_amend3.py"), mode],
                           f"{RUN}/receipts/analyze-{mode}-{int(time.time())}.json.gz", cwd=PKG, timeout=6 * 3600, env=ENV)
    log(f"analyze-{mode}-end", rc=rec["returncode"], stdout=rec["stdout"][-2000:], stderr=rec["stderr"][-2000:])
    return rec["returncode"] == 0


def phase(tag, ids):
    have = generate(tag, ids)
    if have is None or any(i not in have for i in ids):
        return f"generate {tag}"
    rep = assemble(tag, ids, have)
    jud = judge(tag, rep, ids)
    if jud is None:
        return f"judge {tag}"
    if not rejudge(tag, rep, jud):
        return f"rejudge {tag}"
    return None


def finish(started, rc, failed):
    rel = lambda p: os.path.relpath(p, PKG)  # noqa: E731
    outputs = sorted(rel(p) for p in glob.glob(f"{RUN}/*.json*") + glob.glob(f"{RUN}/*.txt")
                     + glob.glob(f"{RUN}/rejudge/*.jsonl") if not p.endswith("extension-run.json"))
    rec = {"ran": True, "amendment": "AMENDMENT-3.md",
           "command": "cd " + PKG + " && environment/.venv/bin/python scripts/amend3_driver.py",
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
    changed = [c for s in SEALS for c in check_seal(PKG, s)]
    log("seal", changed=changed)
    if changed:
        return finish(started, 2, ["seal"])
    if not fetch():
        return finish(started, 1, ["fetch (see AMENDMENT-3 ruling: unrun, no workaround)"])
    failed = []
    bad = phase("llama31-8b-s0-cohortU", cohort_ids(True))
    if bad:
        failed.append(bad)
    elif not analyze("primary"):
        failed.append("analyze primary")
    if not bad:
        bad_a = phase("llama31-8b-s0-cohortA", cohort_ids(False))
        if bad_a:
            failed.append(bad_a)
        elif not analyze("after"):
            failed.append("analyze after")
    return finish(started, 1 if failed else 0, failed)


if __name__ == "__main__":
    sys.exit(main())
