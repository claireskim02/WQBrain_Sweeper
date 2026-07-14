from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd


FAMILY_RULES = [
    ("gap_fade", ["gap", "open / ts_delay(close"]),
    ("breakout_fade", ["breakout", "ts_max(close"]),
    ("liquidity_recovery", ["illiq", "dollar_vol", "liq_improve"]),
    ("active_reversal", ["volume / adv20", "rev"]),
    ("range_reversal", ["high - low", "rev"]),
    ("volatility_compression", ["ts_std_dev(returns", "vol"]),
    ("close_location", ["clv", "close - low", "high - close"]),
    ("correlation", ["ts_corr"]),
]


@dataclass
class FamilyMemory:
    family: str
    observations: int
    best_name: str
    best_fitness: float
    best_sharpe: float
    best_recent_sharpe: float | None
    best_decay: int | None
    best_truncation: float | None
    median_fitness: float
    median_recent_sharpe: float | None


def infer_family(row: pd.Series) -> str:
    name = str(row.get("name", "")).lower()
    expression = str(row.get("expression", "")).lower()
    blob = f"{name} {expression}"
    for family, needles in FAMILY_RULES:
        if any(needle in blob for needle in needles):
            return family
    token = re.split(r"[_\\W]+", name)[0]
    return token or "unknown"


def _number(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        value = value.item()
    return value


def build_memory(csv_paths: list[Path]) -> dict[str, object]:
    frames = []
    for path in csv_paths:
        frame = pd.read_csv(path)
        frame["source"] = str(path)
        frames.append(frame)
    if not frames:
        raise ValueError("No sweep CSVs provided.")

    data = pd.concat(frames, ignore_index=True)
    if "error" in data:
        data = data[data["error"].isna()]
    data["family"] = data.apply(infer_family, axis=1)

    sort_cols = [column for column in ["fitness", "sharpe_2023", "sharpe"] if column in data.columns]
    ranked = data.sort_values(sort_cols, ascending=[False] * len(sort_cols)) if sort_cols else data

    memories: list[FamilyMemory] = []
    for family, group in data.groupby("family"):
        group_ranked = ranked[ranked["family"] == family]
        best = group_ranked.iloc[0]
        memories.append(
            FamilyMemory(
                family=family,
                observations=int(group.shape[0]),
                best_name=str(best.get("name", "")),
                best_fitness=float(best.get("fitness", 0) or 0),
                best_sharpe=float(best.get("sharpe", 0) or 0),
                best_recent_sharpe=_number(best.get("sharpe_2023")),
                best_decay=_number(best.get("decay")),
                best_truncation=_number(best.get("truncation")),
                median_fitness=float(group.get("fitness", pd.Series([0])).median() or 0),
                median_recent_sharpe=_number(group.get("sharpe_2023", pd.Series(dtype=float)).median()),
            )
        )

    memories.sort(key=lambda item: (item.best_fitness, item.best_recent_sharpe or -999), reverse=True)

    return {
        "version": 1,
        "sweeps": [str(path) for path in csv_paths],
        "families": [asdict(memory) for memory in memories],
        "recommendations": make_recommendations(memories),
    }


def make_recommendations(memories: list[FamilyMemory]) -> list[str]:
    recommendations = []
    for memory in memories[:6]:
        if memory.best_fitness >= 1:
            recommendations.append(
                f"Exploit `{memory.family}`: strong robust branch. Sweep nearby lookbacks and keep decay near {memory.best_decay}."
            )
        elif memory.best_recent_sharpe and memory.best_recent_sharpe >= 2:
            recommendations.append(
                f"Develop `{memory.family}`: recent-year behavior is strong but overall fitness is weaker. Add smoothing or risk/liquidity guard."
            )
        elif memory.best_fitness >= 0.4:
            recommendations.append(
                f"Keep `{memory.family}` as secondary: test lower turnover variants and adjacent truncation/decay."
            )
        else:
            recommendations.append(
                f"Deprioritize `{memory.family}` unless a new economic variant changes the structure."
            )
    return recommendations


def print_memory(memory: dict[str, object], top: int) -> None:
    families = memory["families"][:top]
    frame = pd.DataFrame(families)
    columns = [
        "family",
        "observations",
        "best_name",
        "best_fitness",
        "best_sharpe",
        "best_recent_sharpe",
        "best_decay",
        "best_truncation",
        "median_fitness",
    ]
    print(frame[[column for column in columns if column in frame]].to_string(index=False))
    print("\nRecommendations")
    for item in memory["recommendations"][:top]:
        print(f"- {item}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build persistent learning memory from robustness sweeps.")
    parser.add_argument("csv_paths", nargs="+", help="Sweep result CSVs")
    parser.add_argument("--output", default="memory/sweeper_memory.json")
    parser.add_argument("--top", type=int, default=8)
    args = parser.parse_args()

    memory = build_memory([Path(path) for path in args.csv_paths])
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(memory, indent=2), encoding="utf-8")
    print(f"Wrote {out}")
    print_memory(memory, args.top)


if __name__ == "__main__":
    main()
