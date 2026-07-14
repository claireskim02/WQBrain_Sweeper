from __future__ import annotations

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import product
from pathlib import Path

from .data import load_price_csv
from .simulator import SimSettings, simulate


_PANEL = None


def _init_worker(data_path: str) -> None:
    global _PANEL
    _PANEL = load_price_csv(data_path)


def _run_one(args):
    name, expression, settings = args
    if _PANEL is None:
        raise RuntimeError("Worker panel was not initialized.")
    panel = _PANEL
    result = simulate(expression, panel, settings)
    result.pop("daily_pnl", None)
    result.pop("weights", None)
    result.pop("raw_alpha", None)
    result.pop("by_year", None)
    return {
        "name": name,
        "expression": expression,
        "delay": settings.delay,
        "decay": settings.decay,
        "truncation": settings.truncation,
        "neutralization": settings.neutralization,
        **result,
    }


def load_candidates(path: str | Path) -> list[tuple[str, str]]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if "name" not in rows[0] or "expression" not in rows[0]:
        raise ValueError("Candidate CSV must contain name,expression columns.")
    return [(row["name"], row["expression"]) for row in rows]


def _parse_ints(value: str | None, fallback: int) -> list[int]:
    if not value:
        return [fallback]
    return [int(part.strip()) for part in value.split(",") if part.strip()]


def _parse_floats(value: str | None, fallback: float) -> list[float]:
    if not value:
        return [fallback]
    return [float(part.strip()) for part in value.split(",") if part.strip()]


def _parse_strings(value: str | None, fallback: str) -> list[str]:
    if not value:
        return [fallback]
    return [part.strip() for part in value.split(",") if part.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run offline alpha pre-simulations.")
    parser.add_argument("--data", required=True, help="Long OHLCV CSV")
    parser.add_argument("--candidates", required=True, help="CSV with name,expression")
    parser.add_argument("--output", default="offline_results/results.csv")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--delay", type=int, default=1)
    parser.add_argument("--decay", type=int, default=0)
    parser.add_argument("--truncation", type=float, default=0.08)
    parser.add_argument("--neutralization", default="market")
    parser.add_argument("--delays", help="Comma-separated delay sweep, e.g. 0,1")
    parser.add_argument("--decays", help="Comma-separated decay sweep, e.g. 0,4,8,20")
    parser.add_argument("--truncations", help="Comma-separated truncation sweep, e.g. 0.04,0.06,0.08")
    parser.add_argument("--neutralizations", help="Comma-separated neutralization sweep")
    args = parser.parse_args()

    settings_grid = [
        SimSettings(delay=delay, decay=decay, truncation=truncation, neutralization=neutralization)
        for delay, decay, truncation, neutralization in product(
            _parse_ints(args.delays, args.delay),
            _parse_ints(args.decays, args.decay),
            _parse_floats(args.truncations, args.truncation),
            _parse_strings(args.neutralizations, args.neutralization),
        )
    ]
    candidates = load_candidates(args.candidates)
    jobs = [(name, expr, settings) for name, expr in candidates for settings in settings_grid]
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker, initargs=(args.data,)) as executor:
        futures = {
            executor.submit(_run_one, (name, expr, settings)): (name, settings)
            for name, expr, settings in jobs
        }
        for index, future in enumerate(as_completed(futures), 1):
            name, settings = futures[future]
            try:
                row = future.result()
                print(
                    f"[{index}/{len(jobs)}] {name} "
                    f"D{settings.delay}/decay{settings.decay}/trunc{settings.truncation}/"
                    f"{settings.neutralization}: sharpe={row['sharpe']} fitness={row['fitness']}"
                )
            except Exception as exc:
                row = {
                    "name": name,
                    "delay": settings.delay,
                    "decay": settings.decay,
                    "truncation": settings.truncation,
                    "neutralization": settings.neutralization,
                    "error": f"{type(exc).__name__}: {exc}",
                }
                print(f"[{index}/{len(jobs)}] {name}: {row['error']}")
            rows.append(row)
            fieldnames = sorted({key for r in rows for key in r})
            with open(out, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)


if __name__ == "__main__":
    main()
