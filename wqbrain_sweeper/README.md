# WQBrain Sweeper Package

This is a fast local triage engine, not an exact WorldQuant Brain simulator.

It can quickly test hundreds or thousands of price/volume-style ideas on local
daily OHLCV data, then shortlist only the most promising candidates for real
Brain API simulation.

## Data Format

Use one long CSV with:

```text
date,ticker,open,high,low,close,volume
```

Optional columns such as `sector`, `industry`, and `subindustry` are used for
group neutralization/ranking when present.

## Download Sample Price Data

```bash
python3 -m wqbrain_sweeper.download_prices \
  --tickers AAPL,MSFT,NVDA,AMZN,META,GOOGL,JPM,XOM,LLY,AVGO \
  --start 2015-01-01 \
  --end 2025-12-31 \
  --output offline_data/prices/us_prices.csv
```

## Candidate CSV

Create a CSV with `name,expression`:

```csv
name,expression
vol_compression,"vol20 = ts_std_dev(returns,20); vol120 = ts_std_dev(returns,120); alpha = rank(-(vol20 / vol120));"
intraday_reversal,"intraday = close / open - 1; alpha = rank(-ts_mean(intraday, 10));"
```

## Generate Candidate Ideas

This creates a starter set of price/volume expressions:

```bash
python3 -m wqbrain_sweeper.generate_candidates \
  --output offline_data/generated_price_volume.csv
```

## Run Batch

```bash
python3 -m wqbrain_sweeper.batch \
  --data offline_data/prices/us_prices.csv \
  --candidates offline_data/candidates.csv \
  --workers 8 \
  --delay 1 \
  --decay 4 \
  --neutralization market \
  --output offline_results/results.csv
```

## Run A Settings Sweep

The batch runner can test many environments in one pass. Each worker loads the
data once, then reuses it across jobs.

```bash
python3 -m wqbrain_sweeper.batch \
  --data offline_data/prices/us_prices.csv \
  --candidates offline_data/generated_price_volume.csv \
  --workers 8 \
  --delays 1 \
  --decays 0,4,10 \
  --truncations 0.06,0.08 \
  --neutralizations market \
  --output offline_results/generated_price_volume_sweep.csv
```

Sort the result CSV by `fitness`, `sharpe_2023`, or `min_year_sharpe` to choose
which ideas are worth spending real Brain simulations on.

## Supported Fast Expression Subset

- arithmetic: `+ - * / **`
- cross-section: `rank`, `zscore`, `group_rank`, `group_zscore`
- time-series: `ts_mean`, `ts_sum`, `ts_std_dev`, `ts_delay`, `ts_delta`,
  `ts_rank`, `ts_zscore`, `ts_min`, `ts_max`, `ts_corr`
- transforms: `signed_power`, `abs`, `log`, `sqrt`, `power`

Unsupported Brain-only behavior is intentionally omitted: score impact,
self-correlation, exact sub-universe checks, proprietary fields, exact Brain
portfolio construction, pasteurization, and unit handling.
