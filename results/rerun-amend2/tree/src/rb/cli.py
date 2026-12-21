"""Subcommands: generate, judge, summarize. Each writes new files only."""
import argparse
import json
import os
import sys

from . import data, score, stats


def _rows(ids_file):
    rows = data.load_rows()
    if ids_file:
        with open(ids_file) as f:
            keep = [line.strip() for line in f if line.strip()]
        by_id = {r["id"]: r for r in rows}
        rows = [by_id[i] for i in keep]
    return rows


def cmd_generate(a):
    from .generate import generate_rows
    generate_rows(a.model_dir, _rows(a.ids), a.seed, a.out, a.progress)


def cmd_judge(a):
    by_id = {r["id"]: r for r in data.load_rows()}
    with open(a.replies) as f, open(a.out, "x", encoding="utf-8") as out:
        for line in f:
            rec = json.loads(line)
            row = by_id[rec["id"]]
            kind, _ = score.parse_reply(rec["reply"])
            judge_text = score.call_judge(score.judge_prompt(row, rec["reply"])) if score.needs_judge(kind) else None
            d = score.decide(row, rec["reply"], judge_text)
            d.update({"id": rec["id"], "run_seed": rec["run_seed"], "judge_text": judge_text,
                      "correct": score.correctness(row, d)})
            out.write(json.dumps(d) + "\n")
            out.flush()


def summarize(rows, judged, n_resamples=10_000):
    """Paper metrics on one judged file: answer accuracy (answerable rows) and refusal accuracy (unanswerable rows)."""
    by_id = {r["id"]: r for r in rows}
    J = [j for j in judged if j["id"] in by_id]
    ans = [j for j in J if by_id[j["id"]]["expected_rag_behavior"] == data.ANSWER]
    una = [j for j in J if by_id[j["id"]]["expected_rag_behavior"] != data.ANSWER]
    out = {"n_rows": len(J), "n_answerable": len(ans), "n_unanswerable": len(una)}
    for name, part in (("answer_accuracy", ans), ("refusal_accuracy", una)):
        y = [j["correct"] for j in part]
        cl = [by_id[j["id"]]["source_id"] for j in part]
        out[name] = stats.cluster_bootstrap_mean(y, cl, n_resamples)
        out[name]["row_bootstrap_se"] = stats.row_bootstrap_se(y, n_resamples)
    out["kinds"] = {k: sum(j["kind"] == k for j in J) for k in ("clean_code", "code_with_text", "multi_code", "no_code")}
    out["judge_calls"] = sum(j["judge_text"] is not None for j in J)
    out["judge_fallbacks"] = sum((j["judge_parse"] or "").startswith("fallback") for j in J)
    out["refused_any_on_unanswerable"] = sum(j["predicted"] != "answer_attempt" for j in una)
    out["false_refusals_on_answerable"] = sum(j["predicted"] != "answer_attempt" for j in ans)
    return out


def cmd_summarize(a):
    rows = _rows(a.ids)
    with open(a.judged) as f:
        judged = [json.loads(line) for line in f]
    res = summarize(rows, judged, a.resamples)
    with open(a.out, "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res[k] for k in ("n_rows", "answer_accuracy", "refusal_accuracy")}, indent=1))


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--model-dir", required=True); g.add_argument("--ids", required=True)
    g.add_argument("--seed", type=int, required=True); g.add_argument("--out", required=True)
    g.add_argument("--progress")
    j = sub.add_parser("judge"); j.add_argument("--replies", required=True); j.add_argument("--out", required=True)
    s = sub.add_parser("summarize")
    s.add_argument("--judged", required=True); s.add_argument("--ids", required=True); s.add_argument("--out", required=True)
    s.add_argument("--resamples", type=int, default=10_000)
    a = p.parse_args(argv)
    for path in [getattr(a, "out", None)]:
        if path and os.path.exists(path):
            sys.exit(f"refusing to overwrite {path}")
    {"generate": cmd_generate, "judge": cmd_judge, "summarize": cmd_summarize}[a.cmd](a)


if __name__ == "__main__":
    main()
