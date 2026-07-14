from __future__ import annotations

from pathlib import Path

import pandas as pd


REQUIRED_PRICE_COLUMNS = {"date", "ticker", "open", "high", "low", "close", "volume"}


def load_price_csv(path: str | Path) -> pd.DataFrame:
    """Load a long OHLCV CSV into a date/ticker indexed panel."""
    frame = pd.read_csv(path)
    missing = REQUIRED_PRICE_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns in {path}: {sorted(missing)}")

    frame = frame.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame["ticker"] = frame["ticker"].astype(str).str.upper()
    frame = frame.sort_values(["date", "ticker"])
    frame = frame.set_index(["date", "ticker"])

    numeric_cols = [c for c in frame.columns if c not in {"sector", "industry", "subindustry"}]
    frame[numeric_cols] = frame[numeric_cols].apply(pd.to_numeric, errors="coerce")

    close = frame["close"]
    frame["returns"] = close.groupby(level="ticker").pct_change()
    frame["adv20"] = (
        frame["volume"]
        .groupby(level="ticker")
        .rolling(20, min_periods=5)
        .mean()
        .reset_index(level=0, drop=True)
    )
    return frame


def load_price_folder(folder: str | Path) -> pd.DataFrame:
    """Load and concatenate all CSV files in a folder."""
    paths = sorted(Path(folder).glob("*.csv"))
    if not paths:
        raise FileNotFoundError(f"No CSV files found in {folder}")
    frames = [load_price_csv(path).reset_index() for path in paths]
    combined = pd.concat(frames, ignore_index=True)
    combined = combined.drop_duplicates(["date", "ticker"], keep="last")
    tmp = Path(folder) / "_combined_tmp.csv"
    combined.to_csv(tmp, index=False)
    try:
        return load_price_csv(tmp)
    finally:
        tmp.unlink(missing_ok=True)

