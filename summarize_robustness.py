from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


DEFAULT_COLUMNS = [
    "name",
    "delay",
    "decay",
    "truncation",
    "neutralization",
    "sharpe",
    "fitness",
    "returns",
    "turnover",
    "drawdown",
    "min_year_sharpe",
    "sharpe_2023",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Print top rows from an offline robustness sweep.")
    parser.add_argument("csv_path", help="Result CSV from wqbrain_sweeper.batch")
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument(
        "--sort",
        default="fitness,sharpe_2023,sharpe",
        help="Comma-separated descending sort columns",
    )
    parser.add_argument(
        "--unique-name",
        action="store_true",
        help="Show only the best row for each candidate name",
    )
    args = parser.parse_args()

    path = Path(args.csv_path)
    if not path.exists():
        raise SystemExit(f"Missing file: {path}")

    frame = pd.read_csv(path)
    if frame.empty:
        raise SystemExit(f"No rows in {path}")

    sort_columns = [column.strip() for column in args.sort.split(",") if column.strip()]
    sort_columns = [column for column in sort_columns if column in frame.columns]
    if not sort_columns:
        sort_columns = ["fitness"]

    ranked = frame.sort_values(sort_columns, ascending=[False] * len(sort_columns))
    if args.unique_name and "name" in ranked.columns:
        ranked = ranked.groupby("name", sort=False).head(1)

    columns = [column for column in DEFAULT_COLUMNS if column in ranked.columns]
    print(ranked[columns].head(args.top).to_string(index=False))


if __name__ == "__main__":
    main()
