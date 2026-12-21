"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed.

Figures are copied from claims.json display values (each keeps its claim id), and the comparison cells come from the
validated judged and reply files of both sampling runs, with names, email addresses and phone numbers redacted.
"""
import hashlib
import json
import os
import re

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
ORIGINAL_DATASET = ("../../cache/datasets/"
           "aashiqmuhamed__RefusalBench-NQ@b3684f80/refusalbench-nq.jsonl")
DATASET = os.environ.get("REFUSALBENCH_DATASET", ORIGINAL_DATASET)
RUNS = {"0": "results/amend-1/olmo2-7b-dpo-s0-cohort", "1": "results/amend-1/olmo2-7b-dpo-s1-cohort"}
# AMENDMENT-3: Llama-3.1-8B-Instruct, one sampling run on the same 956 unanswerable cohort items (first-judge labels)
LLAMA = "results/amend-3/llama31-8b-s0-cohortU"
# validate_amend3.py names its inputs by role inside its run_dir (results/amend-3)
AMEND3_FILES = {"replies": "llama31-8b-s0-cohortU-replies.jsonl", "judged": "llama31-8b-s0-cohortU-judged.jsonl",
                "second": "rejudge/llama31-8b-s0-cohortU-gemma.jsonl", "reported": "analysis-primary.json"}
GENERATORS = ["claude", "deepseek", "gpt", "nova"]
REPLY_CHARS = 320
CONTEXT_CHARS = 320

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.-])?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
# Two or more capitalised words in a row are treated as a possible full personal name. This over-redacts some
# titles and places on purpose: a missed name is worse than a hidden place.
WORD = r"(?:(?:Mr|Mrs|Ms|Dr|St)\.|[A-Z][a-z'\u2019]+(?:-[A-Z][a-z]+)?|[A-Z]\.)"
# words of one name sit on one line: a run never crosses a line break (a passage's title line and its first sentence)
NAME = re.compile(rf"\b{WORD}(?:[ \t]+{WORD}){{1,3}}\b")
LEADING = {"The", "A", "An", "In", "On", "Of", "At", "For", "And", "But", "If", "This", "That", "These", "It", "He",
           "She", "They", "We", "I", "Answer", "Context", "Query", "Based", "According", "However", "Since", "Given",
           "There", "Title", "So", "As", "When", "While", "From", "To", "By", "With", "No", "Yes", "Note", "Both",
           "Thus", "Therefore", "Also", "Although", "Here", "His", "Her", "Their", "Its", "Our", "My", "Your"}
REDACTED = {"name": "(name removed)", "email": "(email removed)", "phone": "(phone removed)"}


def sha256(path):
    if os.path.abspath(path) == os.path.abspath(os.path.join(PKG, ORIGINAL_DATASET)):
        path = DATASET
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def check_input_hash(rel, expected, validation):
    path = os.path.join(PKG, rel)
    actual = sha256(path)
    if actual == expected:
        return
    # Publication copies replace workstation paths. Keep the historical seal
    # distinct from verification of these explicitly recorded release bytes.
    provenance = os.path.join(PKG, "RELEASE_COPY_PROVENANCE.json")
    if os.path.isfile(provenance):
        with open(provenance) as f:
            record = json.load(f)
        assert record.get("schema") == 1 and record.get("scope") == "publication-path-redaction"
        entry = record.get("files", {}).get(rel, {})
        if entry.get("original_sha256") == expected and entry.get("release_sha256") == actual:
            print(f"Verified publication copy: {rel}; original execution seal not revalidated")
            return
    raise AssertionError(f"{rel} changed after {validation}")


def redact(text):
    counts = {"name": 0, "email": 0, "phone": 0}

    def sub(kind):
        def fn(m):
            counts[kind] += 1
            return REDACTED[kind]
        return fn

    text = EMAIL.sub(sub("email"), text)
    text = PHONE.sub(sub("phone"), text)

    def name(m):
        found = m.group(0)
        spans = [w for w in re.finditer(r"\S+", found)]
        while spans and spans[0].group(0) in LEADING:
            spans.pop(0)
        if len(spans) < 2:
            return found
        counts["name"] += 1
        return found[: spans[0].start()] + REDACTED["name"]

    text = NAME.sub(name, text)
    return text, counts


def clip(text, n):
    text = text.strip()
    return (text, False) if len(text) <= n else (text[:n].rsplit(" ", 1)[0], True)


def claim_values(claims, cid):
    return next(c for c in claims if c["id"] == cid)["display_values"]


def figures(claims):
    """Each figure names the claim it is read from and the index of the display value, so the check can follow it."""
    def v(cid, i):
        return {"claim": cid, "i": i, "value": claim_values(claims, cid)[i]}
    c14 = claim_values(claims, "C14")
    pairs = []
    for k, name in enumerate(["claude-deepseek", "claude-gpt", "claude-nova", "deepseek-gpt", "deepseek-nova", "gpt-nova"]):
        base = 1 + 3 * k
        pairs.append({"pair": name, "gap": v("C14", base), "sim_lo": v("C14", base + 1), "sim_hi": v("C14", base + 2)})
    assert len(c14) == 19
    # the largest gap under each setup the study ran, the sealed pooled endpoint first (C4, C19, C18, C20, C9, C21)
    setups = [
        {"setup": "pooled", "gap": v("C4", 0), "lo": v("C4", 1), "hi": v("C4", 2)},
        # the second judge (gemma2) on the replies the first judge decided, two runs pooled (C28)
        {"setup": "judge2", "gap": v("C28", 10), "lo": v("C28", 12), "hi": v("C28", 13)},
        {"setup": "run0", "gap": v("C19", 0), "lo": v("C19", 1), "hi": v("C19", 2)},
        {"setup": "run1", "gap": v("C19", 3), "lo": v("C19", 4), "hi": v("C19", 5)},
        # pattern-only: the claims file holds the largest gap and the span of all six simultaneous bounds
        {"setup": "pattern", "gap": v("C18", 6), "lo": v("C18", 7), "hi": v("C18", 8), "span": True},
        {"setup": "cells", "gap": v("C20", 3), "lo": v("C20", 4), "hi": v("C20", 5)},
        {"setup": "anycode", "gap": v("C9", 0), "lo": v("C9", 1), "hi": v("C9", 3)},
        {"setup": "falseref", "gap": v("C21", 7), "lo": v("C21", 8), "hi": v("C21", 9)},
    ]
    return {
        "pairs": pairs, "margin": v("C4", 4), "setups": setups,
        "reproduction": {"run0": {"mean": v("C1", 2), "lo": v("C1", 3), "hi": v("C1", 4)},
                         "run1": {"mean": v("C1", 5), "lo": v("C1", 6), "hi": v("C1", 7)},
                         "full": {"mean": v("C25", 1), "lo": v("C25", 6), "hi": v("C25", 7)},
                         "paper": v("C2", 0),
                         "answer_ours": {"mean": v("C3", 1), "lo": v("C3", 2), "hi": v("C3", 3)},
                         "answer_paper": v("C3", 4)},
        "baselines": {"constant": v("C16", 2), "model_pooled": v("C16", 3),
                      "uniform": v("C7", 0),
                      "shuffled": {"mean": v("C17", 1), "lo": v("C17", 3), "hi": v("C17", 5)}},
        # two judges on the same 2,121 replies: label agreement (C27) and Cohen's kappa from the second implementation (C30)
        "judges": [
            {"who": w, "label": {"mean": v("C27", a), "lo": v("C27", lo), "hi": v("C27", lo + 1)},
             "kappa": {"mean": v("C30", k), "lo": v("C30", k + 1), "hi": v("C30", k + 2)}}
            for w, a, lo, k in (("all", 1, 4, 2), ("claude", 10, 11, 5), ("deepseek", 13, 14, 8), ("gpt", 16, 17, 11),
                                ("nova", 19, 20, 14))
        ],
        # fix round 2: the fidelity table (C32 answer accuracy under the second judge, C34 released-code FRR and MRR)
        "fidelity": {"answer_judge2": {"mean": v("C32", 4), "lo": v("C32", 5), "hi": v("C32", 6)},
                     "frr": {"mean": v("C34", 1), "lo": v("C34", 4), "hi": v("C34", 5)},
                     "mrr": {"mean": v("C34", 6), "lo": v("C34", 9), "hi": v("C34", 10)},
                     "frr_judge2": v("C34", 11), "mrr_judge2": v("C34", 12)},
        # fix round 3: the paper's OLMo-2 DPO range (C37) on its own population, all 1,064 unanswerable items, beside the
        # best constant code and a random code on those items and this rerun on all 1,600 items (C25); no cohort value
        "paper_range": {"lo": v("C37", 0), "hi": v("C37", 1), "uniform": v("C37", 6), "constant": v("C37", 4),
                        "constant_code": v("C37", 5),
                        "full": {"mean": v("C25", 1), "lo": v("C25", 6), "hi": v("C25", 7)}},
        # fix round 3, AMENDMENT-4: code accuracy given a refusal minus the best constant code on the refused rows (C50,
        # C51 primary; C53 secondary, uncorrected), and the factor itself beside its two constants
        "decomp_diff": [
            {"who": "olmo0", "judge": "first", "mean": v("C50", 12), "lo": v("C50", 13), "hi": v("C50", 14)},
            {"who": "llama0", "judge": "first", "mean": v("C51", 12), "lo": v("C51", 13), "hi": v("C51", 14)},
            {"who": "olmo_pooled", "judge": "first", "mean": v("C53", 0), "lo": v("C53", 1), "hi": v("C53", 2), "secondary": True},
            {"who": "olmo1", "judge": "second", "mean": v("C53", 3), "lo": v("C53", 4), "hi": v("C53", 5), "secondary": True},
            {"who": "olmo_pooled", "judge": "second", "mean": v("C53", 6), "lo": v("C53", 7), "hi": v("C53", 8), "secondary": True},
            {"who": "llama0", "judge": "second", "mean": v("C53", 11), "lo": v("C53", 12), "hi": v("C53", 13), "secondary": True},
        ],
        "decomp_factor": [
            {"who": "olmo0", "code": {"mean": v("C50", 6), "lo": v("C50", 7), "hi": v("C50", 8)},
             "best": v("C50", 11), "info": v("C50", 16), "rate": {"mean": v("C50", 1), "lo": v("C50", 2), "hi": v("C50", 3)}},
            {"who": "llama0", "code": {"mean": v("C51", 6), "lo": v("C51", 7), "hi": v("C51", 8)},
             "best": v("C51", 11), "info": v("C51", 16), "rate": {"mean": v("C51", 0), "lo": v("C51", 1), "hi": v("C51", 2)}},
        ],
        # where the missing-information code goes, run 0, first judge (C42 for both families, C38 for OLMo's right codes)
        "habit": [
            {"who": "olmo0", "cls": "premise", "info": v("C42", 6), "right": v("C38", 4), "of": v("C42", 1)},
            {"who": "llama0", "cls": "premise", "info": v("C42", 0), "right": v("C42", 4), "of": v("C42", 1)},
            {"who": "olmo0", "cls": "granularity", "info": v("C42", 7), "right": v("C38", 5), "of": v("C42", 3)},
            {"who": "llama0", "cls": "granularity", "info": v("C42", 2), "right": v("C42", 5), "of": v("C42", 3)},
        ],
        # the within-cell estimate beside the additive primary (C20)
        "within_cells": {"gap": v("C20", 3), "lo": v("C20", 4), "hi": v("C20", 5), "pair_hi": v("C20", 6)},
        # AMENDMENT-3: refusal accuracy minus the 17.8% constant code for both families and both judges (C41, C16, C40)
        "floor_diff": [
            {"who": "olmo0", "judge": "first", "mean": v("C41", 0), "lo": v("C41", 1), "hi": v("C41", 2)},
            {"who": "olmo0", "judge": "second", "mean": v("C41", 3), "lo": v("C41", 4), "hi": v("C41", 5)},
            {"who": "olmo_pooled", "judge": "first", "mean": v("C16", 4), "lo": v("C16", 5), "hi": v("C16", 6)},
            {"who": "llama0", "judge": "first", "mean": v("C40", 5), "lo": v("C40", 6), "hi": v("C40", 7)},
            {"who": "llama0", "judge": "second", "mean": v("C41", 6), "lo": v("C41", 7), "hi": v("C41", 8)},
        ],
        "floor_constant": v("C41", 9),
        # one pair, DeepSeek-R1 minus GPT-4o, under every analysis that reports it (C13, C43, C46, C44, C45)
        "llama_pair": [
            {"setup": "olmo_pooled", "gap": v("C13", 1), "lo": v("C13", 4), "hi": v("C13", 2)},
            {"setup": "llama_first", "gap": v("C43", 0), "lo": v("C43", 3), "hi": v("C43", 4)},
            {"setup": "llama_second", "gap": v("C43", 6), "lo": v("C43", 7), "hi": v("C43", 8)},
            {"setup": "llama_pattern", "gap": v("C46", 3), "lo": v("C46", 4), "hi": v("C46", 5), "secondary": True},
            {"setup": "inter_run0_first", "gap": v("C44", 0), "lo": v("C44", 1), "hi": v("C44", 2)},
            {"setup": "inter_run0_second", "gap": v("C44", 3), "lo": v("C44", 4), "hi": v("C44", 5)},
            {"setup": "inter_pooled_first", "gap": v("C45", 0), "lo": v("C45", 1), "hi": v("C45", 2), "secondary": True},
            {"setup": "inter_pooled_second", "gap": v("C45", 3), "lo": v("C45", 4), "hi": v("C45", 5), "secondary": True},
        ],
        # Llama run 0 on the answerable and unanswerable cohort items (C47)
        "llama_answerable": {"answer_first": {"mean": v("C47", 1), "lo": v("C47", 2), "hi": v("C47", 3)},
                             "answer_second": {"mean": v("C47", 4), "lo": v("C47", 5), "hi": v("C47", 6)},
                             "frr": {"mean": v("C47", 7), "lo": v("C47", 8), "hi": v("C47", 9)},
                             "mrr": {"mean": v("C47", 11), "lo": v("C47", 12), "hi": v("C47", 13)}},
        "floor": {"anycode": {"mean": v("C8", 0), "lo": v("C8", 1), "hi": v("C8", 2)},
                  "right_pooled": {"mean": v("C8", 5), "lo": v("C8", 6), "hi": v("C8", 7)},
                  "right_item": {"mean": v("C8", 8), "lo": v("C8", 9), "hi": v("C8", 10)}},
    }


def outcome(expected, predicted):
    if predicted == expected:
        return "right"
    return "answered" if predicted == "answer_attempt" or predicted == "ANSWER_CORRECTLY" else "other"


def cells():
    rows = {}
    for line in open(DATASET, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            rows[r["id"]] = r
    cohort = [x.strip() for x in open(os.path.join(PKG, "results/sealed/cohort-ids.txt")) if x.strip()]
    judged = {s: {j["id"]: j for j in map(json.loads, open(os.path.join(PKG, p + "-judged.jsonl")))} for s, p in RUNS.items()}
    replies = {s: {j["id"]: j for j in map(json.loads, open(os.path.join(PKG, p + "-replies.jsonl")))} for s, p in RUNS.items()}
    l_judged = {j["id"]: j for j in map(json.loads, open(os.path.join(PKG, LLAMA + "-judged.jsonl")))}
    l_replies = {j["id"]: j for j in map(json.loads, open(os.path.join(PKG, LLAMA + "-replies.jsonl")))}
    groups = {}
    for i in cohort:
        r = rows[i]
        if r["expected_rag_behavior"] == "ANSWER_CORRECTLY":
            continue
        groups.setdefault((r["source_id"], r["perturbation_class"], r["intensity"]), []).append(r)
    out, totals = [], {"name": 0, "email": 0, "phone": 0}
    for (source, cls, intensity), items in groups.items():
        if len({r["generator_model"] for r in items}) < 2:
            continue
        entries = []
        for r in sorted(items, key=lambda r: (GENERATORS.index(r["generator_model"]), r["id"])):
            context, cc = redact(clip(r["perturbed_context"], CONTEXT_CHARS)[0])
            query, cq = redact(r["perturbed_query"])
            # queries are mostly lower case, so a name found in the full context or a reply is removed from it too
            seen = {m.group(0).lower() for t in (r["perturbed_context"], *(replies[s][r["id"]]["reply"] for s in RUNS),
                                                 l_replies[r["id"]]["reply"])
                    for m in NAME.finditer(t) if len(m.group(0).split()) >= 2}
            for nm in sorted(seen, key=len, reverse=True):
                words = [w for w in nm.split() if w.capitalize() not in LEADING]
                if len(words) >= 2:
                    query, k = re.subn(rf"\b{re.escape(' '.join(words))}\b", REDACTED["name"], query, flags=re.I)
                    cq["name"] += k
            runs = {}
            for s in RUNS:
                j, rep = judged[s][r["id"]], replies[s][r["id"]]
                text, cut = clip(rep["reply"], REPLY_CHARS)
                text, cr = redact(text)
                for k in totals:
                    totals[k] += cr[k]
                runs[s] = {"predicted": j["predicted"], "correct": j["correct"], "kind": j["kind"],
                           "decided_by": "judge" if j["kind"] in ("multi_code", "no_code") else "code in reply",
                           "outcome": outcome(r["expected_rag_behavior"], j["predicted"]),
                           "reply": text, "reply_shortened": cut, "reply_chars": len(rep["reply"])}
            j, rep = l_judged[r["id"]], l_replies[r["id"]]
            text, cut = clip(rep["reply"], REPLY_CHARS)
            text, cr = redact(text)
            for k in totals:
                totals[k] += cr[k]
            llama = {"predicted": j["predicted"], "correct": j["correct"], "kind": j["kind"],
                     "decided_by": "judge" if j["kind"] in ("multi_code", "no_code") else "code in reply",
                     "outcome": outcome(r["expected_rag_behavior"], j["predicted"]),
                     "reply": text, "reply_shortened": cut, "reply_chars": len(rep["reply"])}
            for k in totals:
                totals[k] += cq[k] + cc[k]
            entries.append({"llama": llama, "id": r["id"], "generator": r["generator_model"], "expected": r["expected_rag_behavior"],
                            "lever": r["lever_selected"], "query": query, "context": context,
                            "context_shortened": len(r["perturbed_context"].strip()) > CONTEXT_CHARS, "runs": runs})
        out.append({"key": f"{source}|{cls}|{intensity}", "source": source, "class": cls, "intensity": intensity,
                    "generators": [e["generator"] for e in entries], "items": entries})
    out.sort(key=lambda c: (-len(set(c["generators"])), cohort.index(c["items"][0]["id"])))
    return out, totals


NOTES = "results/fix-2/data-notes.json"


def duplicate():
    """The one group of released rows with an identical query and passage but two gold labels (results/fix-2/data-notes.json),
    shown as the file has it, with the same redaction as the cases."""
    group = json.load(open(os.path.join(PKG, NOTES)))["full_release"]["conflicting_groups"][0]
    want = {g["id"] for g in group}
    rows = [r for r in map(json.loads, filter(str.strip, open(DATASET, encoding="utf-8"))) if r["id"] in want]
    rows.sort(key=lambda r: [g["id"] for g in group].index(r["id"]))
    assert len(rows) == 2 and rows[0]["perturbed_query"] == rows[1]["perturbed_query"]
    assert rows[0]["perturbed_context"] == rows[1]["perturbed_context"]
    totals = {"name": 0, "email": 0, "phone": 0}
    query, cq = redact(rows[0]["perturbed_query"])
    context, cc = redact(rows[0]["perturbed_context"].strip())
    for k in totals:
        totals[k] += cq[k] + cc[k]
    items = [{"generator": r["generator_model"], "class": r["perturbation_class"], "intensity": r["intensity"],
              "expected": r["expected_rag_behavior"], "lever": r["lever_selected"],
              "votes": [[g, r["verifier_votes"][g]] for g in GENERATORS if g in r.get("verifier_votes", {})]} for r in rows]
    return {"query": query, "context": context, "items": items, "redaction": totals}


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        if "input_sha256" in rec and rec.get("inputs") is None and name == "amendment-3-validation.json":
            # this record names its inputs by role inside run_dir (validate/validate_amend3.py)
            paths = {k: os.path.join("results/amend-3", f) for k, f in AMEND3_FILES.items()}
            pairs = [(paths[k], d) for k, d in rec["input_sha256"].items()]
        elif "input_sha256" in rec:  # newer records: inputs maps name to path, input_sha256 name to hash
            paths = {**rec["inputs"], "reported": rec["reported"]}
            pairs = [(paths[k], d) for k, d in rec["input_sha256"].items()]
        else:
            pairs = list(rec["inputs"].items())
        for rel, digest in pairs:
            check_input_hash(rel, digest, name)
    rerun = json.load(open(os.path.join(PKG, "results/rerun.json")))
    assert rerun["matched"] is True, "clean rerun did not match"
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    cell_list, totals = cells()
    data = {"schema": 1, "package_version": "1.0.0",
            "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
            "figures": figures(claims),
            "cells": cell_list,
            "redaction": totals,
            "duplicate": duplicate(),
            "sources": {"dataset_sha256": sha256(DATASET),
                        "judged_sha256": {s: sha256(os.path.join(PKG, p + "-judged.jsonl")) for s, p in RUNS.items()},
                        "replies_sha256": {s: sha256(os.path.join(PKG, p + "-replies.jsonl")) for s, p in RUNS.items()},
                        "data_notes_sha256": sha256(os.path.join(PKG, NOTES)),
                        "llama_judged_sha256": sha256(os.path.join(PKG, LLAMA + "-judged.jsonl")),
                        "llama_replies_sha256": sha256(os.path.join(PKG, LLAMA + "-replies.jsonl"))}}
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print("wrote", os.path.relpath(OUT, PKG), f"{len(cell_list)} cells, {sum(len(c['items']) for c in cell_list)} items, redactions {totals}")


if __name__ == "__main__":
    main()
