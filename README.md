# WQBrain Sweeper

An AI-assisted alpha robustness lab for testing whether a quantitative signal
survives small changes in expression structure and simulation settings.

The project was built around a practical research problem: an alpha can look
good in one exact configuration, but fail when decay, truncation, delay, or
lookback windows change. `WQBrain Sweeper` creates and evaluates nearby
variants locally, then ranks candidates by robustness metrics before any live
platform testing.

## What It Does

- evaluates a WorldQuant-style Fast Expression subset on local OHLCV data
- generates adjacent alpha variants from price/volume signal families
- sweeps settings such as delay, decay, truncation, and neutralization
- reports rough Sharpe, fitness, returns, turnover, drawdown, per-year
  stability, and recent-year Sharpe
- shortlists candidates for manual validation on WorldQuant Brain or another
  research platform
- builds a lightweight memory of which signal families and settings have worked
  over time

This is a **pre-simulator and robustness filter**, not an official WorldQuant
Brain clone.

## How I Used AI

I used an LLM agent as a research copilot:

1. Start from a seed alpha or economic intuition.
2. Ask the agent to generate adjacent variants: alternate lookbacks, smoothing,
   liquidity overlays, reversal guards, and less correlated transforms.
3. Run the local sweeper over those candidates and nearby settings.
4. Keep branches that remain robust across environments.
5. Save sweep results into a local memory file so future sweeps can prioritize
   branches and settings that historically behaved well.
6. Manually validate shortlisted candidates on the platform.

The AI accelerated ideation, while the sweeper acted as a quantitative filter
against one-off overfitting.

## Project Structure

```text
wqbrain_sweeper/
  fast_expr.py                 Fast Expression subset evaluator
  simulator.py                 Local portfolio construction and metrics
  batch.py                     Parallel expression/settings sweeper
  generate_fresh_candidates.py Broad candidate generator
  generate_developed_candidates.py Targeted branch development generator
  download_prices.py           Sample OHLCV downloader
  learning.py                  Persistent sweep-memory builder
docs/
  methodology.md               Research workflow
  architecture.md              System architecture
  presentation_notes.md         Short presentation talking points
examples/
  presentation_candidates.csv   Small safe demo candidate set
  sample_robustness_results.csv Example top-ranked output
```

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Quick Start

Download a small sample OHLCV panel:

```bash
python3 -m wqbrain_sweeper.download_prices \
  --tickers AAPL,MSFT,NVDA,AMZN,META,GOOGL,JPM,XOM,LLY,AVGO \
  --start 2018-01-01 \
  --end 2025-12-31 \
  --output data/prices/sample_us_prices.csv
```

Run a robustness sweep:

```bash
python3 -m wqbrain_sweeper.batch \
  --data data/prices/sample_us_prices.csv \
  --candidates examples/presentation_candidates.csv \
  --workers 4 \
  --delays 1 \
  --decays 0,4,10 \
  --truncations 0.06,0.08 \
  --neutralizations market \
  --output results/presentation_sweep.csv
```

Summarize the top candidates:

```bash
python3 summarize_robustness.py results/presentation_sweep.csv --top 10 --unique-name
```

Build the agent memory from one or more sweep files:

```bash
python3 build_memory.py \
  examples/sample_robustness_results.csv \
  --output memory/sweeper_memory.json
```

This creates a compact JSON summary of which signal families worked best, what
settings they preferred, and what should be explored next.

## Example Output

```text
name                         decay  sharpe  fitness  drawdown  min_year_sharpe  sharpe_2023
gap_fade_z_liq_63              10   1.1553   1.2236    0.0551           0.3273       2.3708
gap_fade_z_liq_120             10   1.0262   1.1621    0.0718          -0.0365       1.9868
breakout_fade_quality_liq_120  10   0.7628   0.8201    0.1043          -0.2056       2.8929
```

## Learning Loop

The project includes a simple persistent-learning layer. It is not training a
neural network; it is giving the research agent memory.

After each robustness sweep, `wqbrain_sweeper.learning`:

- tags each candidate by signal family, such as `gap_fade`,
  `breakout_fade`, or `liquidity_recovery`
- records the best settings and robustness metrics for each family
- stores a compact memory file under `memory/`
- emits recommendations like "exploit this family", "develop this branch with
  a guard", or "deprioritize this weak family"

That memory can guide the next round of LLM-generated variants, making the
sweeper more targeted over time.

## Limitations

This tool is intentionally lightweight. It does not reproduce:

- official Brain score impact
- self-correlation checks
- sub-universe pass/fail logic
- proprietary Brain datasets
- exact pasteurization, unit handling, or portfolio construction

Its purpose is faster local triage and robustness screening.

## Safety

No credentials are required for the offline sweeper. Keep any live platform
credentials out of this repository.
