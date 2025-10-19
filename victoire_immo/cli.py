from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .pipeline import PipelineConfig, run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Victoire Immo CSV processing CLI")
    parser.add_argument("input_csv", type=str, help="Path to input CSV file")
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output file path (CSV). If omitted, will write to output/processed.csv",
    )
    parser.add_argument(
        "--no-dedupe",
        action="store_true",
        help="Disable deduplication step",
    )
    parser.add_argument(
        "--dedupe-columns",
        nargs="*",
        default=None,
        help="Columns to use for deduplication (override default)",
    )

    args = parser.parse_args()

    config = PipelineConfig(dedupe_on_columns=args.dedupe_columns) if args.dedupe_columns else None

    df = run_pipeline(args.input_csv, dedupe=not args.no_dedupe, config=config)

    output_path = args.output or str(Path("output") / "processed.csv")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Wrote {len(df)} rows to {output_path}")


if __name__ == "__main__":
    main()
