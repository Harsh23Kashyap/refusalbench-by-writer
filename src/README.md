# src

`rb/` is the study code, sealed with PROTOCOL.md (results/freeze.json): data loading and the salted development split (data.py), the released prompts (prompts.py), MLX generation (generate.py), refusal-code parsing and scoring (score.py), the source-cluster bootstrap and fixed-effects contrasts (stats.py) and the command line (cli.py). Do not edit these files; a change needs a new amendment and seal.

Tests: `environment/.venv/bin/python -m pytest -q tests` from the package folder.
