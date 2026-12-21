"""AMENDMENT-1: run the sealed scripts/analyze.py unchanged, reading judged files from results/amend-1/.

Only the input directory changes (analyze.SEALED); the model, endpoint, resampling, margin and output path
(results/extension/analysis.json, refused if it exists) are the sealed ones.
"""
import importlib.util
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("analyze", os.path.join(PKG, "scripts", "analyze.py"))
analyze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze)
analyze.SEALED = os.path.join(PKG, "results", "amend-1")

if __name__ == "__main__":
    analyze.main()
