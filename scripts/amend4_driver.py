"""AMENDMENT-4 driver. No model call. Steps, each with its own gzip receipt in results/amend-4/receipts/:
  1 fix3_zero_compute.py   ruling 2 recomputation (constant tables, populations)
  2 analyze_amend4.py      the decomposition (item 1 and 2)
  3 coverage_amend4.py     the coverage simulation (item 3), inside prt heavy with PRT_HEAVY_GB=2
A failed step is logged and kept; later steps still run. Writes results/amend-4/extension-run.json at the end.
"""
import json
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = "../../toolkit"
sys.path.insert(0, TOOLKIT)
from prt.integrity import append_progress, check_seal, open_new, run_with_receipt  # noqa: E402

RUN = os.path.join(PKG, "results", "amend-4")
PY = os.path.join(PKG, "environment", ".venv", "bin", "python")
LOG = os.path.join(RUN, "launcher.jsonl")
SEALS = ["results/freeze.json"] + [f"results/amend-{i}/freeze.json" for i in (1, 2, 3, 4)]


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def main():
    changed = [c for s in SEALS for c in check_seal(PKG, s)]
    if changed:
        sys.exit(f"seal check failed: {changed}")
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    steps = [
        ("zero_compute", [PY, "scripts/fix3_zero_compute.py"], ["results/amend-4/zero-compute.json"], 600),
        ("decomposition", [PY, "scripts/analyze_amend4.py"], ["results/amend-4/decomposition.json"], 1800),
        ("coverage", ["python3", "-m", "prt", "heavy", "--", PY, os.path.join(PKG, "scripts/coverage_amend4.py")],
         ["results/amend-4/coverage.json", "results/amend-4/coverage-progress.jsonl"], 5400),
    ]
    started = now()
    record = {"ran": True, "amendment": "AMENDMENT-4.md", "command": f"cd {PKG} && python3 scripts/amend4_driver.py",
              "started": started, "steps": [], "outputs": [], "receipts": 0}
    worst = 0
    for name, cmd, outs, timeout in steps:
        append_progress(LOG, {"t": now(), "step": name, "event": "start", "cmd": cmd})
        cwd = TOOLKIT if name == "coverage" else PKG
        e = dict(env, PRT_HEAVY_GB="2") if name == "coverage" else env
        rec = run_with_receipt(cmd, os.path.join(RUN, "receipts", f"{name}.json.gz"), cwd=cwd, timeout=timeout, env=e)
        record["receipts"] += 1
        rc = rec["returncode"]
        worst = worst if rc == 0 else (rc if rc is not None else 124)
        append_progress(LOG, {"t": now(), "step": name, "event": "end", "returncode": rc,
                              "timed_out": rec["timed_out"], "seconds": rec["seconds"]})
        record["steps"].append({"step": name, "returncode": rc, "timed_out": rec["timed_out"],
                                "seconds": rec["seconds"], "receipt": f"results/amend-4/receipts/{name}.json.gz"})
        record["outputs"] += [o for o in outs if os.path.exists(os.path.join(PKG, o))]
    record["outputs"] += ["results/amend-4/launcher.jsonl"]
    record["finished"] = now()
    record["exit_code"] = worst
    if worst:
        record["failure_kept"] = "see steps; every receipt is kept"
    with open_new(os.path.join(RUN, "extension-run.json")) as f:
        json.dump(record, f, indent=1)
    print(json.dumps(record, indent=1))
    return 0 if worst == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
