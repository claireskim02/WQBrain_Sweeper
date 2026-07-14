from __future__ import annotations

import argparse
import datetime as dt
import time
from pathlib import Path

import pandas as pd
import requests


STOOQ_URL = "https://stooq.com/q/d/l/"
YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"


def _unix(date: str) -> int:
    return int(dt.datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())


def fetch_yahoo(ticker: str, start: str, end: str) -> pd.DataFrame:
    params = {
        "period1": _unix(start),
        "period2": _unix(end) + 86400,
        "interval": "1d",
        "events": "history",
    }
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(YAHOO_URL.format(ticker=ticker.upper()), params=params, headers=headers, timeout=30)
    response.raise_for_status()
    result = (response.json().get("chart", {}).get("result") or [None])[0]
    if not result:
        raise ValueError(f"No data for {ticker}")
    timestamps = result.get("timestamp") or []
    quote = (result.get("indicators", {}).get("quote") or [{}])[0]
    frame = pd.DataFrame(
        {
            "date": pd.to_datetime(timestamps, unit="s").date,
            "ticker": ticker.upper(),
            "open": quote.get("open"),
            "high": quote.get("high"),
            "low": quote.get("low"),
            "close": quote.get("close"),
            "volume": quote.get("volume"),
        }
    )
    return frame.dropna(subset=["open", "high", "low", "close"])


def fetch_stooq(ticker: str, start: str, end: str) -> pd.DataFrame:
    symbol = f"{ticker.lower()}.us"
    params = {"s": symbol, "d1": start.replace("-", ""), "d2": end.replace("-", ""), "i": "d"}
    response = requests.get(STOOQ_URL, params=params, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    response.raise_for_status()
    if response.text.strip().lower().startswith("no data"):
        raise ValueError(f"No data for {ticker}")

    from io import StringIO

    frame = pd.read_csv(StringIO(response.text))
    frame.columns = [c.lower() for c in frame.columns]
    if "date" not in frame or frame.empty:
        raise ValueError(f"No rows for {ticker}")
    frame["ticker"] = ticker.upper()
    return frame[["date", "ticker", "open", "high", "low", "close", "volume"]]


def main() -> None:
    parser = argparse.ArgumentParser(description="Download daily US OHLCV data from Stooq.")
    parser.add_argument("--tickers", required=True, help="Comma-separated tickers, e.g. AAPL,MSFT,NVDA")
    parser.add_argument("--start", default="2015-01-01")
    parser.add_argument("--end", default="2025-12-31")
    parser.add_argument("--output", default="offline_data/prices/us_prices.csv")
    parser.add_argument("--sleep", type=float, default=0.25)
    args = parser.parse_args()

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames = []
    for ticker in [t.strip().upper() for t in args.tickers.split(",") if t.strip()]:
        try:
            try:
                frame = fetch_yahoo(ticker, args.start, args.end)
            except Exception:
                frame = fetch_stooq(ticker, args.start, args.end)
        except Exception as exc:
            print(f"{ticker}: {type(exc).__name__}: {exc}")
            continue
        print(f"{ticker}: {len(frame)} rows")
        frames.append(frame)
        time.sleep(args.sleep)

    if not frames:
        raise SystemExit("No data downloaded.")
    pd.concat(frames, ignore_index=True).to_csv(out, index=False)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
