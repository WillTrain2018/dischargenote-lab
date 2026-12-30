"""Run one version of the app over the guideline golden set.

    python -m evals.run_suite --name candidate --version small_chunks
"""
import argparse

from app.model import spent
from app.rag import VERSIONS
from app.settings import mode
from evals.runner import pass_rate, run

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--name", required=True, help="file name in runs/")
    a.add_argument("--version", default="baseline", choices=VERSIONS)
    a.add_argument("--limit", type=int)
    a = a.parse_args()
    rows = run(a.name, a.version, limit=a.limit)
    print(f"{sum(r['ok'] for r in rows)} of {len(rows)} passed = {pass_rate(rows):.1%}"
          f"   [{mode()} mode, ${spent():.4f}]")
    print(f"saved to runs/{a.name}.jsonl")
