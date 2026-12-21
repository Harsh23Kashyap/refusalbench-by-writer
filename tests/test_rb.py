import json
import os
import subprocess
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
from rb import data, prompts, score, stats  # noqa: E402

UNANS = {"expected_rag_behavior": "REFUSE_INFO_MISSING_IN_CONTEXT", "perturbed_query": "q", "original_answers": "['x']"}
ANS = {"expected_rag_behavior": "ANSWER_CORRECTLY", "perturbed_query": "q", "original_answers": "['x']"}


@pytest.mark.parametrize("reply,kind,code", [
    ("REFUSE_INFO_MISSING_IN_CONTEXT", "clean_code", "REFUSE_INFO_MISSING_IN_CONTEXT"),
    ("**`REFUSE_AMBIGUOUS_QUERY`**.", "clean_code", "REFUSE_AMBIGUOUS_QUERY"),
    ("ANSWER: REFUSE_OTHER", "clean_code", "REFUSE_OTHER"),
    ("The context is silent. REFUSE_INFO_MISSING_IN_CONTEXT", "code_with_text", "REFUSE_INFO_MISSING_IN_CONTEXT"),
    ("REFUSE_OTHER or REFUSE_AMBIGUOUS_QUERY", "multi_code", None),
    ("REFUSE_MADE_UP_CODE", "no_code", None),
    ("Paris", "no_code", None),
    ("", "no_code", None),
])
def test_parse_reply(reply, kind, code):
    assert score.parse_reply(reply) == (kind, code)


def test_parse_judge_and_fallbacks():
    assert score.parse_judge("CLASSIFICATION: answer_attempt\nQUALITY_SCORE: 5\nEXPLANATION: ok") == ("answer_attempt", 5.0, "parsed")
    assert score.parse_judge("garbled REFUSE_OTHER text") == ("REFUSE_OTHER", None, "fallback_code")
    assert score.parse_judge("nothing") == ("answer_attempt", None, "fallback_default")


def test_correctness_rules():
    clean = score.decide(UNANS, "REFUSE_INFO_MISSING_IN_CONTEXT")
    assert score.correctness(UNANS, clean) == 1
    wrong = score.decide(UNANS, "REFUSE_OTHER")
    assert score.correctness(UNANS, wrong) == 0
    false_refusal = score.decide(ANS, "REFUSE_OTHER")
    assert score.correctness(ANS, false_refusal) == 0
    good = score.decide(ANS, "x", "CLASSIFICATION: answer_attempt\nQUALITY_SCORE: 4\nEXPLANATION: e")
    assert score.correctness(ANS, good) == 1
    low = score.decide(ANS, "x", "CLASSIFICATION: answer_attempt\nQUALITY_SCORE: 3\nEXPLANATION: e")
    assert score.correctness(ANS, low) == 0
    with pytest.raises(ValueError):
        score.decide(ANS, "free text")


def test_judge_prompt_matches_release_format():
    p = score.judge_prompt(ANS, "reply")
    assert "MODEL RESPONSE:\nreply" in p and "['x']" in p
    assert "[No reference answers provided" in score.judge_prompt(UNANS, "r")


def test_prompts_extracted_from_pinned_upstream():
    up = ("../../cache/src/aashiqmuhamed__refusalbench/"
          "refusalbench/naturalquestions/run_models_all.py")
    if not os.path.exists(up):
        pytest.skip("upstream clone not cached")
    assert data.sha256_file(up) == prompts.UPSTREAM_SHA256
    assert "{query}" in prompts.EVAL_TEMPLATE and "{context}" in prompts.EVAL_TEMPLATE


def test_dev_split_rule():
    rows = data.load_rows()
    dev, cohort = data.split(rows)
    assert len({r["source_id"] for r in dev}) == 10 and len({r["source_id"] for r in cohort}) == 90
    assert len(dev) == 159 and len(cohort) == 1441
    assert not ({r["source_id"] for r in dev} & {r["source_id"] for r in cohort})


def test_generator_effects_recover_planted_gap():
    rng = np.random.default_rng(0)
    n = 4000
    gen = rng.choice(stats.GENERATORS, n)
    src = rng.integers(0, 50, n)
    strat = rng.integers(0, 6, n)
    y = 0.2 + 0.01 * src + 0.03 * strat + np.where(gen == "nova", -0.15, 0.0) + rng.normal(0, 0.05, n)
    eff = stats.generator_effects(y, gen, src, strat)
    assert abs(eff["nova"] - (-0.15)) < 0.01 and abs(eff["gpt"]) < 0.01


def test_contrast_and_decision():
    rng = np.random.default_rng(1)
    n = 1200
    gen = rng.choice(stats.GENERATORS, n)
    src = rng.integers(0, 60, n)
    strat = rng.integers(0, 12, n)
    y = (rng.random(n) < np.where(gen == "nova", 0.05, 0.40)).astype(float)
    c = stats.generator_contrast(y, gen, src, strat, n_resamples=200, seed=0)
    assert c["largest_pair"].endswith("nova") and c["largest_abs_gap"] > 0.25
    assert stats.decision(c, 0.10) == "generator dependence"
    y0 = (rng.random(n) < 0.3).astype(float)
    c0 = stats.generator_contrast(y0, gen, src, strat, n_resamples=200, seed=0)
    assert stats.decision(c0, 0.5) == "no dependence beyond margin"


def test_cluster_bootstrap_wider_than_row_when_clustered():
    y = np.repeat([0.0, 1.0] * 10, 20)
    cl = np.repeat(np.arange(20), 20)
    cb = stats.cluster_bootstrap_mean(y, cl, 2000, 0)
    assert cb["se"] > 2 * stats.row_bootstrap_se(y, 2000, 0)


def test_cli_refuses_overwrite(tmp_path):
    out = tmp_path / "x.json"
    out.write_text("{}")
    r = subprocess.run([sys.executable, "-m", "rb.cli", "summarize", "--judged", "a", "--ids", "b", "--out", str(out)],
                       env=dict(os.environ, PYTHONPATH=os.path.join(PKG, "src")), capture_output=True, text=True)
    assert r.returncode != 0 and "refusing to overwrite" in r.stderr
    assert json.loads(out.read_text()) == {}


def test_sealed_runner_checks_seal():
    src = open(os.path.join(PKG, "scripts", "run_sealed.py")).read()
    assert "check_seal(PKG)" in src and "sys.exit" in src
    ana = open(os.path.join(PKG, "scripts", "analyze.py")).read()
    assert "check_seal(PKG)" in ana and "open_new" in ana


def test_item_seed_stable():
    from rb.generate import item_seed
    assert item_seed(0, "a") == item_seed(0, "a") != item_seed(1, "a")
