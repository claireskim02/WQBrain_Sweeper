# Methodology: AI-Assisted Alpha Robustness Testing

## Problem

An alpha can look good in one exact configuration but fail when a small setting
changes. That is a classic overfitting warning sign. The workflow here is
designed to ask a more useful question:

> Does the economic intuition survive nearby expression and environment
> changes?

## Workflow

1. **Seed**
   - Start with a signal idea, for example gap reversal, liquidity recovery, or
     breakout fade.

2. **LLM-assisted variant generation**
   - Ask an LLM agent to create adjacent versions of the same idea:
     - alternate lookback windows
     - smoothed vs unsmoothed signals
     - liquidity overlays
     - reversal or risk guards
     - simpler and more conservative variants

3. **Local robustness sweep**
   - Run each expression over a grid of settings:
     - `delay`
     - `decay`
     - `truncation`
     - neutralization group when local metadata is available

4. **Robustness scoring**
   - Prefer candidates that are not just high overall Sharpe, but also:
     - remain positive in recent years
     - avoid extreme drawdown
     - do not rely on one very specific decay/truncation
     - have stable turnover
     - make economic sense

5. **Platform validation**
   - Only the shortlist is worth testing on WorldQuant Brain.
   - Live Brain checks are still required for score impact, self-correlation,
     sub-universe Sharpe, and official pass/fail status.

## What This Catches

- fragile formulas that only work at one exact horizon
- variants that collapse when decay changes
- branches with good in-sample performance but weak recent-year behavior
- ideas that are basically the same signal under superficial rewrites

## What This Does Not Claim

This is not a perfect clone of WorldQuant Brain. It is a research triage layer.
Its job is to reduce wasted platform runs and make alpha development less
ad hoc.

