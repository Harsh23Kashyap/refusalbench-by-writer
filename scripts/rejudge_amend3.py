"""AMENDMENT-3 second judge (copy of the sealed scripts/rejudge_amend2.py with the output directory changed): re-judge every judge-decided reply with gemma2:9b-instruct-q4_K_M.

Usage: rejudge_amend2.py <tag> <replies.jsonl> <judged.jsonl>
Reads the first judge's file only to find which replies it decided (judge_text not null). The prompt is the
released judge prompt built by the sealed rb.score.judge_prompt: query, reply and reference answers, with no row id
and no generator name, so the second judge is blind to the generator. Output goes to a new part file
results/amend-3/rejudge/<tag>-gemma-part<k>.jsonl holding only ids not already judged in earlier parts; when every
id is present the parts are assembled into <tag>-gemma.jsonl in the first judge's row order.
"""
import glob
import json
import os
import sys
import urllib.request

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")
from prt.integrity import open_new  # noqa: E402
from rb import data, score  # noqa: E402

OUT = os.path.join(PKG, "results", "amend-3", "rejudge")
URL = "http://127.0.0.1:11434/api/generate"
MODEL = "gemma2:9b-instruct-q4_K_M"
# num_ctx 8192 is gemma2's full window and the orchestrator's cap; prompt_eval_count is kept to show no truncation
OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": 256}


def complete(path):
    got = {}
    with open(path, "rb") as f:
        for raw in f:
            if raw.endswith(b"\n"):
                try:
                    rec = json.loads(raw)
                except ValueError:
                    continue
                got.setdefault(rec["id"], raw.decode("utf-8"))
    return got


def call(prompt):
    body = json.dumps({"model": MODEL, "prompt": prompt, "stream": False, "options": OPTIONS}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        r = json.loads(resp.read())
    return r["response"], r.get("prompt_eval_count")


def main():
    tag, replies_path, judged_path = sys.argv[1:4]
    os.makedirs(OUT, exist_ok=True)
    final = f"{OUT}/{tag}-gemma.jsonl"
    if os.path.exists(final):
        return 0
    by_id = {r["id"]: r for r in data.load_rows()}
    replies = {k: json.loads(v) for k, v in complete(replies_path).items()}
    with open(judged_path) as f:
        judged = [json.loads(line) for line in f]
    todo = [j for j in judged if j["judge_text"] is not None]
    done = {}
    part_files = sorted(glob.glob(f"{OUT}/{tag}-gemma-part*.jsonl"))
    for p in part_files:
        for k, v in complete(p).items():
            done.setdefault(k, v)
    missing = [j for j in todo if j["id"] not in done]
    if missing:
        k = 1 + max([int(p.rsplit("-part", 1)[1].split(".")[0]) for p in part_files], default=0)
        with open_new(f"{OUT}/{tag}-gemma-part{k}.jsonl") as out:
            for j in missing:
                row, rep = by_id[j["id"]], replies[j["id"]]
                text, n_prompt = call(score.judge_prompt(row, rep["reply"]))
                d = score.decide(row, rep["reply"], text)
                rec = {"id": j["id"], "run_seed": rep["run_seed"], "judge_model": MODEL, "judge_text": text,
                       "prompt_eval_count": n_prompt, "kind": d["kind"], "predicted": d["predicted"],
                       "score": d["score"], "judge_parse": d["judge_parse"], "correct": score.correctness(row, d)}
                out.write(json.dumps(rec) + "\n")
                out.flush()
                done[j["id"]] = json.dumps(rec) + "\n"
    with open_new(final) as f:
        for j in todo:
            f.write(done[j["id"]])
    print(json.dumps({"tag": tag, "rows": len(todo)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
