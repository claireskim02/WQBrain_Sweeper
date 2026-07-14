from __future__ import annotations

import argparse
import csv
from itertools import product
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate fresh price/volume candidates for offline triage.")
    parser.add_argument("--output", default="offline_data/fresh_price_volume_candidates.csv")
    args = parser.parse_args()

    rows: list[dict[str, str]] = []

    def add(name: str, expression: str) -> None:
        rows.append({"name": name, "expression": expression})

    ret_horizons = [3, 5, 10, 20, 40, 63, 120]
    short_windows = [3, 5, 10, 20]
    medium_windows = [20, 40, 63]
    long_windows = [60, 120, 252]

    for s, l in product(short_windows, long_windows):
        if s >= l:
            continue
        add(
            f"amihud_liquidity_improve_{s}_{l}",
            "dollar_vol = close * volume; "
            "illiq = abs(returns) / dollar_vol; "
            f"alpha = rank(-(ts_mean(illiq, {s}) / ts_mean(illiq, {l})));",
        )
        add(
            f"turnover_compression_{s}_{l}",
            f"turn = volume / ts_mean(volume, {l}); "
            f"alpha = rank(-(ts_mean(turn, {s}) / ts_mean(turn, {l})));",
        )
        add(
            f"range_efficiency_{s}_{l}",
            "range = (high - low) / close; "
            f"trend = abs(ts_delta(close, {s}) / ts_delay(close, {s})); "
            f"noise = ts_mean(range, {s}) / ts_mean(range, {l}); "
            "alpha = rank(trend - noise);",
        )
        add(
            f"realized_skew_proxy_{s}_{l}",
            f"pos = ts_mean(max(returns, 0), {s}); "
            f"neg = ts_mean(abs(min(returns, 0)), {s}); "
            f"alpha = rank((pos - neg) / (ts_std_dev(returns, {l}) + 0.0001));",
        )

    for h in ret_horizons:
        add(
            f"gap_fade_{h}",
            "gap = open / ts_delay(close, 1) - 1; "
            f"alpha = rank(-ts_mean(gap, {h}));",
        )
        add(
            f"gap_continuation_{h}",
            "gap = open / ts_delay(close, 1) - 1; "
            f"alpha = rank(ts_mean(gap, {h}));",
        )
        add(
            f"open_to_close_quality_{h}",
            "oc = close / open - 1; "
            "co = open / ts_delay(close, 1) - 1; "
            f"alpha = rank(ts_mean(oc - co, {h}));",
        )
        add(
            f"downside_vol_easing_{h}",
            "down = min(returns, 0); "
            f"alpha = rank(-ts_delta(ts_std_dev(down, {h}), {h}));",
        )
        add(
            f"upside_downside_balance_{h}",
            "up = max(returns, 0); down = abs(min(returns, 0)); "
            f"alpha = rank(ts_mean(up, {h}) - ts_mean(down, {h}));",
        )
        add(
            f"clv_accumulation_{h}",
            "clv = ((close - low) - (high - close)) / (high - low); "
            f"alpha = rank(ts_sum(clv * volume / adv20, {h}));",
        )
        add(
            f"range_breakout_quality_{h}",
            f"breakout = close / ts_max(close, {h}) - 1; "
            f"range = ts_mean((high - low) / close, {h}); "
            "alpha = rank(breakout - range);",
        )

    for v, m in product([10, 20, 40], [20, 63, 120]):
        add(
            f"quiet_uptrend_{v}_{m}",
            f"quiet = rank(-(ts_std_dev(returns, {v}) / ts_std_dev(returns, 252))); "
            f"mom = rank(ts_delta(close, {m}) / ts_delay(close, {m})); "
            "alpha = 0.55 * quiet + 0.30 * mom + 0.15 * rank(adv20);",
        )
        add(
            f"dry_uptrend_{v}_{m}",
            f"dry = rank(-(ts_mean(volume / adv20, {v}))); "
            f"mom = rank(ts_delta(close, {m}) / ts_delay(close, {m})); "
            "alpha = 0.55 * dry + 0.30 * mom + 0.15 * rank(adv20);",
        )
        add(
            f"liquidity_recovery_reversal_{v}_{m}",
            "dollar_vol = close * volume; "
            "illiq = abs(returns) / dollar_vol; "
            f"liq_improve = rank(-ts_delta(ts_zscore(illiq, 252), {v})); "
            f"rev = rank(-(ts_delta(close, {m}) / ts_delay(close, {m}))); "
            "alpha = 0.50 * liq_improve + 0.35 * rev + 0.15 * rank(adv20);",
        )
        add(
            f"range_dry_momentum_{v}_{m}",
            f"range_dry = rank(-(ts_mean((high - low) / close, {v}) / ts_mean((high - low) / close, 120))); "
            f"vol_dry = rank(-ts_mean(volume / adv20, {v})); "
            f"mom = rank(ts_delta(close, {m}) / ts_delay(close, {m})); "
            "alpha = 0.35 * range_dry + 0.30 * vol_dry + 0.25 * mom + 0.10 * rank(adv20);",
        )

    for c in [60, 120, 252]:
        add(
            f"volume_return_corr_positive_{c}",
            f"corr = ts_corr(returns, volume / adv20, {c}); "
            "alpha = rank(corr);",
        )
        add(
            f"volume_return_corr_negative_{c}",
            f"corr = ts_corr(returns, volume / adv20, {c}); "
            "alpha = rank(-corr);",
        )
        add(
            f"range_return_corr_fade_{c}",
            "range = (high - low) / close; "
            f"corr = ts_corr(returns, range, {c}); "
            "alpha = rank(-corr);",
        )

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "expression"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} candidates to {out}")


if __name__ == "__main__":
    main()
