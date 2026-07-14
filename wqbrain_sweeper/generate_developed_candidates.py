from __future__ import annotations

import argparse
import csv
from itertools import product
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate developed candidates from local survivor branches.")
    parser.add_argument("--output", default="offline_data/developed_price_volume_candidates.csv")
    args = parser.parse_args()

    rows: list[dict[str, str]] = []

    def add(name: str, expression: str) -> None:
        rows.append({"name": name, "expression": expression})

    for h in [20, 40, 63, 90, 120]:
        add(
            f"gap_fade_smooth_liq_{h}",
            "gap = open / ts_delay(close, 1) - 1; "
            f"gap_sig = rank(-ts_mean(gap, {h})); "
            f"stable = rank(-ts_std_dev(gap, {h})); "
            "alpha = 0.70 * gap_sig + 0.15 * stable + 0.15 * rank(adv20);",
        )
        add(
            f"gap_fade_z_liq_{h}",
            "gap = open / ts_delay(close, 1) - 1; "
            "z = ts_zscore(gap, 252); "
            f"gap_sig = rank(-ts_mean(z, {h})); "
            "alpha = 0.82 * gap_sig + 0.18 * rank(adv20);",
        )
        add(
            f"gap_fade_with_reversal_{h}",
            "gap = open / ts_delay(close, 1) - 1; "
            f"gap_sig = rank(-ts_mean(gap, {h})); "
            f"rev = rank(-(ts_delta(close, {h}) / ts_delay(close, {h}))); "
            "alpha = 0.62 * gap_sig + 0.23 * rev + 0.15 * rank(adv20);",
        )
        add(
            f"gap_fade_not_lowliq_{h}",
            "gap = open / ts_delay(close, 1) - 1; "
            f"gap_sig = rank(-ts_mean(gap, {h})); "
            f"vol_ok = rank(ts_mean(volume / adv20, {max(5, h // 4)})); "
            "alpha = 0.72 * gap_sig + 0.13 * vol_ok + 0.15 * rank(adv20);",
        )
        add(
            f"gap_fade_minus_intraday_{h}",
            "gap = open / ts_delay(close, 1) - 1; "
            "oc = close / open - 1; "
            f"sig = rank(-ts_mean(gap, {h}) - 0.5 * ts_mean(oc, {h})); "
            "alpha = 0.82 * sig + 0.18 * rank(adv20);",
        )

    for liq_h, rev_h, liq_w, rev_w in product([10, 20, 40, 63], [10, 20, 40, 63], [0.45, 0.55, 0.65], [0.20, 0.30, 0.40]):
        if liq_w + rev_w >= 0.9:
            continue
        liq_tail = round(1 - liq_w - rev_w, 2)
        add(
            f"liq_recovery_rev_l{liq_h}_r{rev_h}_w{int(liq_w*100)}_{int(rev_w*100)}",
            "dollar_vol = close * volume; "
            "illiq = abs(returns) / dollar_vol; "
            f"liq_improve = rank(-ts_delta(ts_zscore(illiq, 252), {liq_h})); "
            f"rev = rank(-(ts_delta(close, {rev_h}) / ts_delay(close, {rev_h}))); "
            f"alpha = {liq_w:.2f} * liq_improve + {rev_w:.2f} * rev + {liq_tail:.2f} * rank(adv20);",
        )

    for h in [10, 20, 40, 63, 120]:
        add(
            f"inverted_clv_distribution_{h}",
            "clv = ((close - low) - (high - close)) / (high - low); "
            f"alpha = rank(-ts_sum(clv * volume / adv20, {h}));",
        )
        add(
            f"inverted_clv_distribution_liq_{h}",
            "clv = ((close - low) - (high - close)) / (high - low); "
            f"sig = rank(-ts_sum(clv * volume / adv20, {h})); "
            "alpha = 0.82 * sig + 0.18 * rank(adv20);",
        )
        add(
            f"breakout_fade_quality_{h}",
            f"breakout = close / ts_max(close, {h}) - 1; "
            f"range = ts_mean((high - low) / close, {h}); "
            "alpha = rank(-(breakout - range));",
        )
        add(
            f"breakout_fade_quality_liq_{h}",
            f"breakout = close / ts_max(close, {h}) - 1; "
            f"range = ts_mean((high - low) / close, {h}); "
            "sig = rank(-(breakout - range)); "
            "alpha = 0.82 * sig + 0.18 * rank(adv20);",
        )

    for v, m in product([10, 20, 40], [20, 63, 120]):
        add(
            f"active_reversal_{v}_{m}",
            f"active = rank(ts_mean(volume / adv20, {v})); "
            f"rev = rank(-(ts_delta(close, {m}) / ts_delay(close, {m}))); "
            "alpha = 0.50 * active + 0.35 * rev + 0.15 * rank(adv20);",
        )
        add(
            f"range_active_reversal_{v}_{m}",
            f"range_active = rank(ts_mean((high - low) / close, {v}) / ts_mean((high - low) / close, 120)); "
            f"rev = rank(-(ts_delta(close, {m}) / ts_delay(close, {m}))); "
            "alpha = 0.45 * range_active + 0.40 * rev + 0.15 * rank(adv20);",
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
