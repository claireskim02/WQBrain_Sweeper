# Presentation Notes

## One-Sentence Pitch

I built an AI-assisted alpha robustness lab that uses an LLM agent to generate
nearby alpha variants and a local simulator to stress test whether the signal
survives adjacent settings before I spend live WorldQuant Brain runs.

## Short Version

Instead of submitting one formula and hoping it works, I used an LLM agent to
explore the neighborhood around a signal. For each candidate, the tool sweeps
settings like decay, truncation, and delay, and compares overall performance
with recent-year behavior. This helps distinguish a robust signal from a formula
that only works in one exact configuration.

## What To Show

1. `wqbrain_sweeper/fast_expr.py`
   - Shows that expressions are actually parsed and evaluated locally.

2. `wqbrain_sweeper/batch.py`
   - Shows parallel sweeps across expressions and settings.

3. `offline_results/developed_price_volume_sweep.csv`
   - Shows the output table with Sharpe, fitness, turnover, drawdown,
     `min_year_sharpe`, and `sharpe_2023`.

4. `examples/presentation_candidates.csv`
   - Shows a clean sample of candidate expressions.

## Nice Example To Explain

Seed idea:

```text
Some stocks repeatedly gap up or down overnight. Instead of trusting one raw
gap formula, the agent generated variants using z-scored gaps, alternate
lookback windows, liquidity overlays, and reversal guards.
```

Robustness question:

```text
Does the gap-fade signal still work if I change the lookback from 63 to 90 or
120 days, or decay from 4 to 10?
```

## Honest Limitation

This is not the official Brain simulator. It cannot know Brain score impact or
self-correlation. It is a prefilter that makes the research process faster and
less overfit.

