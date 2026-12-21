# tests

Unit tests for src/rb (parsing, scoring, the split, the bootstrap). Run `environment/.venv/bin/python -m pytest -q tests` from the package folder. One test reads the upstream RefusalBench clone in the shared cache and is skipped when it is absent. test_rb.py is sealed with PROTOCOL.md.
