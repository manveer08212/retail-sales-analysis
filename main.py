"""
main.py  –  Retail Sales Performance Analysis System
runs the full pipeline end-to-end.

Usage:
    python main.py                     # full run
    python main.py --no-viz            # skip chart generation
    python main.py --db postgresql://… # also push to PostgreSQL
"""

import argparse
import time
from pathlib import Path

from src.extract   import load_csv
from src.transform import run_pipeline
from src.features  import run_feature_engineering
from src.visualize import run_all_plots

DATA_DIR = Path(__file__).parent / "data"


def parse_args():
    p = argparse.ArgumentParser(description="Retail Sales Performance Analysis")
    p.add_argument("--csv",    default=str(DATA_DIR / "transactions.csv"),
                   help="Path to transactions CSV")
    p.add_argument("--no-viz", action="store_true",
                   help="Skip visualisation step")
    p.add_argument("--db",     default=None,
                   help="PostgreSQL connection string (optional)")
    return p.parse_args()


def main():
    args = parse_args()
    t0   = time.time()

    # ── 1. Extract ────────────────────────────────────────────────────────────
    raw = load_csv(Path(args.csv))

    # ── 2. Transform ──────────────────────────────────────────────────────────
    tables = run_pipeline(raw)

    # ── 3. Feature Engineering ────────────────────────────────────────────────
    tables = run_feature_engineering(tables)

    # ── 4. (Optional) Push to PostgreSQL ─────────────────────────────────────
    if args.db:
        from src.extract import get_engine, push_to_db
        engine = get_engine(args.db)
        for name, df in tables.items():
            push_to_db(df, name, engine)

    # ── 5. Visualise ──────────────────────────────────────────────────────────
    if not args.no_viz:
        run_all_plots(tables)

    elapsed = time.time() - t0
    print(f"\n✅  Pipeline complete in {elapsed:.1f}s")
    print("   Outputs saved to  →  outputs/")


if __name__ == "__main__":
    main()
