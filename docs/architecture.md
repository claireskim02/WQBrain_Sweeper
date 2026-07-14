# Architecture

## Components

```text
LLM / agent reasoning
        |
        v
candidate expression CSV
        |
        v
wqbrain_sweeper.fast_expr       parses a practical subset of Fast Expression
wqbrain_sweeper.simulator       builds delayed/decayed/truncated daily portfolios
wqbrain_sweeper.batch           runs many candidates/settings in parallel
wqbrain_sweeper.learning        summarizes past sweeps into persistent memory
        |
        v
ranked robustness results + branch memory
        |
        v
next candidate generation or manual platform testing
```

## Key Files

- `wqbrain_sweeper/fast_expr.py`
  - Evaluates a subset of Fast Expression syntax.
  - Supports functions such as `rank`, `zscore`, `ts_mean`, `ts_delta`,
    `ts_zscore`, `ts_corr`, and `group_rank`.

- `wqbrain_sweeper/simulator.py`
  - Applies delay, decay, neutralization, truncation, and portfolio
    normalization.
  - Computes rough Sharpe, returns, turnover, drawdown, per-year stats, and
    recent-year metrics.

- `wqbrain_sweeper/batch.py`
  - Runs candidate expressions over a settings grid.
  - Uses multiple worker processes for fast local sweeps.

- `wqbrain_sweeper/generate_fresh_candidates.py`
  - Generates broad first-pass price/volume candidates.

- `wqbrain_sweeper/generate_developed_candidates.py`
  - Generates targeted variants from branches that survived the first pass.

- `wqbrain_sweeper/learning.py`
  - Reads previous sweep results.
  - Tags candidate families.
  - Stores which settings and structures worked best.
  - Emits recommendations for the next sweep.

## Why This Is Useful

The live platform is the final source of truth, but running every idea there is
slow and expensive in attention. This local layer lets the agent rapidly reject
weak or fragile branches and reserve platform tests for better candidates.

The memory layer adds continuity: later sweeps are not independent one-off
searches, because the agent can reuse evidence from prior branches.

## Relationship To LLMs

The robustness lab is model-agnostic: candidate expressions can come from
ChatGPT/Codex, a local Ollama model, manual research, or previous alpha
patterns. The package focuses on the testing and memory layer after ideas are
generated.
