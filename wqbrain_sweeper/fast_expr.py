from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class EvalContext:
    panel: pd.DataFrame

    def field_env(self) -> dict[str, object]:
        env: dict[str, object] = {}
        for column in self.panel.columns:
            env[column] = self.panel[column]
        env.update(function_env(self.panel))
        env.update({"market": "market", "sector": "sector", "industry": "industry", "subindustry": "subindustry"})
        return env


def _by_ticker(series: pd.Series):
    return series.groupby(level="ticker", group_keys=False)


def _by_date(series: pd.Series):
    return series.groupby(level="date", group_keys=False)


def _rolling(series: pd.Series, window: int, func: str, min_periods: int | None = None) -> pd.Series:
    minp = min_periods or max(2, min(window, max(3, window // 3)))
    rolled = getattr(_by_ticker(series).rolling(window, min_periods=minp), func)()
    return rolled.reset_index(level=0, drop=True)


def rank(x: pd.Series) -> pd.Series:
    return _by_date(x).rank(pct=True)


def zscore(x: pd.Series) -> pd.Series:
    mean = _by_date(x).transform("mean")
    std = _by_date(x).transform("std").replace(0, np.nan)
    return (x - mean) / std


def ts_mean(x: pd.Series, d: int) -> pd.Series:
    return _rolling(x, int(d), "mean")


def ts_sum(x: pd.Series, d: int) -> pd.Series:
    return _rolling(x, int(d), "sum")


def ts_std_dev(x: pd.Series, d: int) -> pd.Series:
    return _rolling(x, int(d), "std")


def ts_delay(x: pd.Series, d: int) -> pd.Series:
    return _by_ticker(x).shift(int(d))


def ts_delta(x: pd.Series, d: int) -> pd.Series:
    return x - ts_delay(x, int(d))


def ts_rank(x: pd.Series, d: int) -> pd.Series:
    def last_rank(values: pd.Series) -> float:
        return values.rank(pct=True).iloc[-1]

    return (
        _by_ticker(x)
        .rolling(int(d), min_periods=max(3, min(int(d), int(d) // 3)))
        .apply(last_rank, raw=False)
        .reset_index(level=0, drop=True)
    )


def ts_zscore(x: pd.Series, d: int) -> pd.Series:
    mean = ts_mean(x, d)
    std = ts_std_dev(x, d).replace(0, np.nan)
    return (x - mean) / std


def ts_min(x: pd.Series, d: int) -> pd.Series:
    return _rolling(x, int(d), "min")


def ts_max(x: pd.Series, d: int) -> pd.Series:
    return _rolling(x, int(d), "max")


def ts_corr(x: pd.Series, y: pd.Series, d: int) -> pd.Series:
    pieces = []
    for ticker, xs in _by_ticker(x):
        ys = y.xs(ticker, level="ticker", drop_level=False).reindex(xs.index)
        corr = xs.rolling(int(d), min_periods=max(5, int(d) // 3)).corr(ys)
        pieces.append(corr)
    return pd.concat(pieces).sort_index()


def signed_power(x: pd.Series, power: float) -> pd.Series:
    return np.sign(x) * np.abs(x) ** power


def group_rank(x: pd.Series, group: str = "market", panel: pd.DataFrame | None = None) -> pd.Series:
    if panel is None or group == "market" or group not in panel.columns:
        return rank(x)
    key = panel[group].fillna("UNKNOWN")
    frame = pd.DataFrame({"x": x, "g": key})
    return frame.groupby([frame.index.get_level_values("date"), "g"])["x"].rank(pct=True)


def group_zscore(x: pd.Series, group: str = "market", panel: pd.DataFrame | None = None) -> pd.Series:
    if panel is None or group == "market" or group not in panel.columns:
        return zscore(x)
    key = panel[group].fillna("UNKNOWN")
    frame = pd.DataFrame({"x": x, "g": key})
    grouped = frame.groupby([frame.index.get_level_values("date"), "g"])["x"]
    return (x - grouped.transform("mean")) / grouped.transform("std").replace(0, np.nan)


def function_env(panel: pd.DataFrame) -> dict[str, object]:
    return {
        "rank": rank,
        "zscore": zscore,
        "ts_mean": ts_mean,
        "ts_sum": ts_sum,
        "ts_std_dev": ts_std_dev,
        "ts_delay": ts_delay,
        "ts_delta": ts_delta,
        "ts_rank": ts_rank,
        "ts_zscore": ts_zscore,
        "ts_min": ts_min,
        "ts_max": ts_max,
        "ts_corr": ts_corr,
        "signed_power": signed_power,
        "abs": np.abs,
        "log": np.log,
        "sqrt": np.sqrt,
        "power": np.power,
        "min": np.minimum,
        "max": np.maximum,
        "group_rank": lambda x, group="market": group_rank(x, group, panel),
        "group_zscore": lambda x, group="market": group_zscore(x, group, panel),
    }


def _clean_expression(expr: str) -> str:
    expr = expr.strip()
    expr = re.sub(r"//.*", "", expr)
    expr = expr.replace("^", "**")
    return expr


def evaluate(expression: str, panel: pd.DataFrame) -> pd.Series:
    """Evaluate a practical subset of WorldQuant Fast Expression."""
    env = EvalContext(panel).field_env()
    alpha = None
    statements = [s.strip() for s in _clean_expression(expression).split(";") if s.strip()]
    for statement in statements:
        if "=" in statement and not re.search(r"[<>!]=|==", statement):
            name, rhs = statement.split("=", 1)
            name = name.strip()
            env[name] = eval(rhs.strip(), {"__builtins__": {}}, env)
            if name == "alpha":
                alpha = env[name]
        else:
            alpha = eval(statement, {"__builtins__": {}}, env)
            env["alpha"] = alpha
    if alpha is None:
        raise ValueError("Expression did not produce alpha.")
    if not isinstance(alpha, pd.Series):
        alpha = pd.Series(alpha, index=panel.index)
    return alpha.replace([math.inf, -math.inf], np.nan).sort_index()

