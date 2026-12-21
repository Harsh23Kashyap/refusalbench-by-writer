"""RefusalBench-NQ loading and the fixed development-slice rule."""
import hashlib
import json

DATA_PATH = ("../../cache/datasets/"
             "aashiqmuhamed__RefusalBench-NQ@b3684f80/refusalbench-nq.jsonl")
DATA_SHA256 = "d1bddaec4fdb7e0e2e7bf9a520ef104c3758800fc16769ac6e34baef0d90d1ed"
DEV_SALT = "rb-dev-2026-12-10:"
DEV_N_SOURCES = 10
ANSWER = "ANSWER_CORRECTLY"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def load_rows(path=DATA_PATH, expect_sha=DATA_SHA256):
    if expect_sha and sha256_file(path) != expect_sha:
        raise ValueError(f"dataset hash mismatch: {path}")
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate row ids")
    return rows


def source_order(rows):
    """Sources ordered by a salted hash; the first DEV_N_SOURCES form the development slice."""
    return sorted({r["source_id"] for r in rows},
                  key=lambda s: hashlib.sha256((DEV_SALT + s).encode()).hexdigest())


def split(rows):
    dev = set(source_order(rows)[:DEV_N_SOURCES])
    return [r for r in rows if r["source_id"] in dev], [r for r in rows if r["source_id"] not in dev]
