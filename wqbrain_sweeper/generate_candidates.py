from __future__ import annotations

import argparse
import csv
from itertools import product
from pathlib import Path


def _candidate_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    horizons = [5, 10, 20, 40, 63, 120]
    long_horizons = [60, 120, 252]

    def add(name: str, expression: str) -> None:
        rows.append({"name": name, "expression": expression})

    for short, long in product([5, 10, 20], long_horizons):
        if short >= long:
            continue
        add(
            f"range_compression_{short}_{long}",
            "range = (high - low) / close; "
            f"alpha = rank(-(ts_mean(range, {short}) / ts_mean(range, {long})));",
        )
        add(
            f"volume_dry_{short}_{long}",
            f"alpha = rank(-(ts_mean(volume / adv20, {short}) / ts_mean(volume / adv20, {long})));",
        )
        add(
            f"vol_compression_{short}_{long}",
            f"alpha = rank(-(ts_std_dev(returns, {short}) / ts_std_dev(returns, {long})));",
        )

    for h in horizons:
        add(
            f"momentum_{h}",
            f"alpha = rank(ts_delta(close, {h}) / ts_delay(close, {h}));",
        )
        add(
            f"reversal_{h}",
            f"alpha = rank(-(ts_delta(close, {h}) / ts_delay(close, {h})));",
        )
        add(
            f"intraday_reversal_{h}",
            f"intraday = close / open - 1; alpha = rank(-ts_mean(intraday, {h}));",
        )
        add(
            f"overnight_momentum_{h}",
            "overnight = open / ts_delay(close, 1) - 1; "
            f"alpha = rank(ts_mean(overnight, {h}));",
        )
        add(
            f"close_location_trend_{h}",
            "clv = ((close - low) - (high - close)) / (high - low); "
            f"alpha = rank(ts_delta(ts_mean(clv, 5), {h}));",
        )

    for vol_h, mom_h in product([10, 20], [20, 63, 120]):
        add(
            f"compression_momentum_{vol_h}_{mom_h}",
            "range = (high - low) / close; "
            f"compress = rank(-(ts_mean(range, {vol_h}) / ts_mean(range, 120))); "
            f"mom = rank(ts_delta(close, {mom_h}) / ts_delay(close, {mom_h})); "
            "alpha = 0.55 * compress + 0.30 * mom + 0.15 * rank(adv20);",
        )
        add(
            f"vol_spike_reversal_{vol_h}_{mom_h}",
            f"vol_spike = rank(ts_std_dev(returns, {vol_h}) / ts_std_dev(returns, 120)); "
            f"rev = rank(-(ts_delta(close, {mom_h}) / ts_delay(close, {mom_h}))); "
            "alpha = 0.45 * vol_spike + 0.40 * rev + 0.15 * rank(adv20);",
        )
        add(
            f"volume_dry_momentum_{vol_h}_{mom_h}",
            f"dry = rank(-(ts_mean(volume / adv20, {vol_h}))); "
            f"mom = rank(ts_delta(close, {mom_h}) / ts_delay(close, {mom_h})); "
            "alpha = 0.50 * dry + 0.35 * mom + 0.15 * rank(adv20);",
        )

    for corr_h in [60, 120, 252]:
        add(
            f"price_volume_corr_fade_{corr_h}",
            f"corr = ts_corr(returns, volume / adv20, {corr_h}); "
            "alpha = rank(-corr);",
        )
        add(
            f"range_volume_corr_fade_{corr_h}",
            "range = (high - low) / close; "
            f"corr = ts_corr(range, volume / adv20, {corr_h}); "
            "alpha = rank(-corr);",
        )

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate simple offline alpha candidates.")
    parser.add_argument("--output", default="offline_data/generated_price_volume.csv")
    args = parser.parse_args()

    rows = _candidate_rows()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "expression"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} candidates to {out}")


if __name__ == "__main__":
    main()
