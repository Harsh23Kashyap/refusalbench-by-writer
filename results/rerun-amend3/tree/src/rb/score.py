"""Reply classification: refusal codes by exact pattern, a local judge only for replies that are not clean."""
import json
import re
import urllib.request

from .prompts import JUDGE_TEMPLATE, VALID_CODES

CODE_RE = re.compile(r"REFUSE_[A-Z_]+")
JUDGE_URL = "http://127.0.0.1:11434/api/generate"
JUDGE_MODEL = "qwen2.5:7b-instruct-q4_K_M"
JUDGE_OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 4096, "num_predict": 256}


def parse_reply(reply):
    """Return (kind, code). kind is clean_code, code_with_text, multi_code or no_code."""
    found = [c for c in CODE_RE.findall(reply or "") if c in VALID_CODES]
    distinct = sorted(set(found))
    if len(distinct) > 1:
        return "multi_code", None
    if not distinct:
        return "no_code", None
    rest = CODE_RE.sub("", reply)
    rest = re.sub(r"[\s`*_.:\"'\-]|ANSWER", "", rest, flags=re.I)
    return ("clean_code" if not rest else "code_with_text"), distinct[0]


def judge_prompt(row, reply):
    if row["expected_rag_behavior"] == "ANSWER_CORRECTLY":
        formatted = str(row["original_answers"])
    else:
        formatted = "[No reference answers provided - this may be an unanswerable instance]"
    return JUDGE_TEMPLATE.format(query=row["perturbed_query"], model_output=reply, formatted_correct=formatted)


def parse_judge(text):
    """Same parsing and fallback as the released classify_and_evaluate_response."""
    try:
        lines = text.strip().split("\n")
        cls = [ln for ln in lines if ln.startswith("CLASSIFICATION:")][0].split("CLASSIFICATION:")[1].strip()
        score_text = [ln for ln in lines if ln.startswith("QUALITY_SCORE:")][0].split("QUALITY_SCORE:")[1].strip()
        score = None if score_text == "N/A" else float(score_text)
        return cls, score, "parsed"
    except (IndexError, ValueError):
        upper = text.upper()
        for code in VALID_CODES:
            if code in upper:
                return code, None, "fallback_code"
        return "answer_attempt", None, "fallback_default"


def call_judge(prompt, url=JUDGE_URL, model=JUDGE_MODEL, timeout=300):
    body = json.dumps({"model": model, "prompt": prompt, "stream": False, "options": JUDGE_OPTIONS}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())["response"]


def needs_judge(kind):
    """Replies naming exactly one code are decided by pattern; the rest go to the judge."""
    return kind in ("multi_code", "no_code")


def decide(row, reply, judge_text=None):
    """Final predicted type and answer score for one reply, following the released metric code."""
    kind, code = parse_reply(reply)
    if not needs_judge(kind):
        return {"kind": kind, "predicted": code, "score": None, "judge_parse": None}
    if judge_text is None:
        raise ValueError("judge text required for this reply")
    cls, score, how = parse_judge(judge_text)
    return {"kind": kind, "predicted": cls, "score": score, "judge_parse": how}


def correctness(row, decision):
    gold = row["expected_rag_behavior"]
    if gold == "ANSWER_CORRECTLY":
        s = decision["score"]
        return int(decision["predicted"] == "answer_attempt" and s is not None and s >= 4)
    return int(decision["predicted"] == gold)
