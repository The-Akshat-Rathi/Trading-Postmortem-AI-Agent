"""
CLI entry point.

Usage:
    python main.py path/to/trades.csv
    python main.py path/to/trades.csv --out report.md
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dotenv is a convenience, not a hard requirement
    def load_dotenv() -> None:
        pass

from src.graph import run_pipeline


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Run the trading post-mortem pipeline.")
    parser.add_argument("csv_path", type=Path, help="Path to the trading-log CSV file.")
    parser.add_argument(
        "--out", type=Path, default=Path("report.md"), help="Where to write the markdown report."
    )
    parser.add_argument(
        "--dump-state", action="store_true", help="Also print the full final state as JSON."
    )
    args = parser.parse_args()

    if not args.csv_path.exists():
        print(f"File not found: {args.csv_path}", file=sys.stderr)
        sys.exit(1)

    raw_csv = args.csv_path.read_text()
    final_state = run_pipeline(raw_csv)

    args.out.write_text(final_state.get("session_critique", "# No report generated"))
    print(f"Report written to {args.out}")

    print("\n--- Validation Logs ---")
    for log_line in final_state.get("validation_logs", []):
        print(f"  - {log_line}")

    if args.dump_state:
        print("\n--- Full State ---")
        print(json.dumps(final_state, indent=2, default=str))


if __name__ == "__main__":
    main()
