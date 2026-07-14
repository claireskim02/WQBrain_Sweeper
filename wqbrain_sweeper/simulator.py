from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .fast_expr import evaluate


@dataclass
class SimSettings:
    delay: int = 1
    decay: int = 0
    truncation: float = 0.08
    neutralization: str = "market"
    universe: str = "ALL"


def _neutralize(signal: pd.Series, panel: pd.DataFrame, group: str) -> pd.Series:
    group = group.lower()
    if group == "market" or group not in panel.columns:
        return signal - signal.groupby(level="date").transform("mean")
    key = panel[group].fillna("UNKNOWN")
    frame = pd.DataFrame({"signal": signal, "group": key})
    grouped = frame.groupby([frame.index.get_level_values("date"), "group"])["signal"]
    return signal - grouped.transform("mean")


def _decay(signal: pd.Series, decay: int) -> pd.Series:
    if decay <= 1:
        return signal
    return (
        signal.groupby(level="ticker", group_keys=False)
        .rolling(decay, min_periods=1)
        .mean()
        .reset_index(level=0, drop=True)
    )


def _weights(signal: pd.Series, panel: pd.DataFrame, settings: SimSettings) -> pd.Series:
    x = signal.groupby(level="ticker").shift(settings.delay)
    x = _decay(x, settings.decay)
    x = _neutralize(x, panel, settings.neutralization)
    x = x.groupby(level="date").transform(lambda s: s.clip(s.quantile(0.01), s.quantile(0.99)))
    denom = x.abs().groupby(level="date").transform("sum").replace(0, np.nan)
    w = x / denom
    if settings.truncation:
        w = w.clip(-settings.truncation, settings.truncation)
        denom2 = w.abs().groupby(level="date").transform("sum").replace(0, np.nan)
        w = w / denom2
    return w.fillna(0)


def _max_drawdown(cumulative: pd.Series) -> float:
    high = cumulative.cummax()
    drawdown = cumulative / high - 1
    return float(drawdown.min())


def simulate(expression: str, panel: pd.DataFrame, settings: SimSettings | None = None) -> dict[str, object]:
    settings = settings or SimSettings()
    raw = evaluate(expression, panel)
    weights = _weights(raw, panel, settings)
    fwd_returns = panel["returns"].groupby(level="ticker").shift(-1).fillna(0)
    pnl_by_name = weights * fwd_returns
    daily = pnl_by_name.groupby(level="date").sum().dropna()
    turnover = weights.groupby(level="ticker").diff().abs().groupby(level="date").sum().mean()

    def stats_for(series: pd.Series) -> dict[str, float]:
        mean = series.mean()
        std = series.std()
        sharpe_value = float(np.sqrt(252) * mean / std) if std and not np.isnan(std) else 0.0
        annual_return_value = float(mean * 252)
        cumulative_value = (1 + series).cumprod()
        drawdown_value = _max_drawdown(cumulative_value) if not cumulative_value.empty else 0.0
        return {
            "sharpe": sharpe_value,
            "returns": annual_return_value,
            "drawdown": abs(drawdown_value),
        }

    overall = stats_for(daily)
    sharpe = overall["sharpe"]
    annual_return = overall["returns"]
    cumulative = (1 + daily).cumprod()
    drawdown = overall["drawdown"]
    fitness = float(sharpe * np.sqrt(abs(annual_return) / max(turnover or 1e-9, 1e-9))) if sharpe > 0 else 0.0
    by_year = {
        int(year): {
            key: round(value, 4)
            for key, value in stats_for(year_daily).items()
        }
        for year, year_daily in daily.groupby(daily.index.year)
        if year_daily.shape[0] > 20
    }

    return {
        "sharpe": round(sharpe, 4),
        "fitness": round(fitness, 4),
        "returns": round(annual_return, 4),
        "turnover": round(float(turnover or 0), 4),
        "drawdown": round(drawdown, 4),
        "min_year_sharpe": round(min((row["sharpe"] for row in by_year.values()), default=0.0), 4),
        "sharpe_2023": by_year.get(2023, {}).get("sharpe"),
        "returns_2023": by_year.get(2023, {}).get("returns"),
        "days": int(daily.shape[0]),
        "by_year": by_year,
        "daily_pnl": daily,
        "weights": weights,
        "raw_alpha": raw,
    }
