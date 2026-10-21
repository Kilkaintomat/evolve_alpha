"""Daily/hourly panel contract. Missing observations are allowed; ambiguous keys are not."""
from __future__ import annotations

import os
import numpy as np
import pandas as pd


def validate_panel(panel: pd.DataFrame, *, required=(), source="panel", contour=None) -> None:
    def fail(message):
        raise ValueError(f"{source}: {message}")
    if not isinstance(panel.index, pd.MultiIndex) or list(panel.index.names) != ["begin", "secid"]:
        fail("index must be MultiIndex(begin, secid)")
    if panel.empty:
        fail("panel is empty")
    if panel.index.has_duplicates:
        fail(f"duplicate (begin, secid): {panel.index[panel.index.duplicated()][0]}")
    if panel.columns.has_duplicates:
        fail("duplicate column names")
    dates = panel.index.get_level_values("begin")
    if not isinstance(dates, pd.DatetimeIndex) or dates.hasnans:
        fail("begin must contain non-null pandas datetime64 values")
    contour = contour or ("intraday_hour" if os.getenv("ALPHA_EVAL_RESAMPLE", "1d") == "1h" else "daily")
    if contour not in {"daily", "intraday_hour"}:
        fail(f"unknown contour: {contour}")
    if dates.tz is not None:
        fail("begin must be timezone-naive, interpreted as Europe/Moscow")
    if contour == "daily" and not dates.equals(dates.normalize()):
        fail("daily begin must be a timezone-naive session date at 00:00, interpreted as Europe/Moscow")
    if contour == "intraday_hour" and not dates.equals(dates.floor("h")):
        fail("hourly begin must identify the start of an hour in Europe/Moscow")
    names = panel.index.get_level_values("secid")
    if any(not isinstance(s, str) or not s.strip() for s in names.unique()):
        fail("secid must be a nonempty string")
    missing = sorted(set(required) - set(panel.columns))
    if missing:
        fail("missing columns: " + ", ".join(missing))
    for col in panel.columns:
        if col == "sector":
            continue
        if not pd.api.types.is_numeric_dtype(panel[col]):
            fail(f"{col}: expected numeric values, got {panel[col].dtype}")
        if np.isinf(panel[col].to_numpy(dtype=float, na_value=np.nan)).any():
            fail(f"{col}: infinite values are forbidden; use NaN for unavailable observations")
    for col in ("open", "high", "low", "close", "adj_close", "vwap"):
        if col in panel and (panel[col].dropna() <= 0).any():
            fail(f"{col}: available prices must be positive")
    for col in ("volume", "value", "dividend"):
        if col in panel and (panel[col].dropna() < 0).any():
            fail(f"{col}: negative values are forbidden")


def derive_price_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Causal total-return price and trailing dividend yield on the full session grid.

    close/dividend are already in continuous split-adjusted units. Keep gaps as NaN;
    dividends without an observable price are retained as reference events, not returns.
    """
    validate_panel(panel, required=("close", "dividend"), contour="daily")
    panel = panel.sort_index().copy()
    close = panel.close.unstack("secid")
    div = panel.dividend.unstack("secid").fillna(0.0)
    ret = ((close + 0.87 * div) / close.shift(1) - 1).clip(-1, 1)
    growth = (1 + ret.fillna(0.0)).cumprod()
    # first() uses the first available price; no future value is exposed before that date.
    anchors = panel.close.groupby(level="secid").first()
    adj = growth.mul(anchors, axis=1).where(close.notna())
    dy = (div / close).rolling(252, min_periods=60).sum()
    for name, wide in (("ret", ret), ("adj_close", adj), ("div_yield", dy)):
        wide.index.name, wide.columns.name = "begin", "secid"
        panel[name] = wide.stack(future_stack=True).reindex(panel.index)
    return panel


def factor_frame(panel: pd.DataFrame, result) -> pd.DataFrame:
    """Normalize the two supported alpha outputs, rejecting unknown/duplicate labels."""
    if isinstance(result, pd.Series) and isinstance(result.index, pd.MultiIndex):
        if list(result.index.names) != ["begin", "secid"] or result.index.has_duplicates:
            raise ValueError("alpha Series must have unique (begin, secid) keys")
        result = result.unstack("secid")
    if not isinstance(result, pd.DataFrame) or isinstance(result.index, pd.MultiIndex):
        raise ValueError("entrypoint(panel) must return a wide DataFrame or a (begin, secid) Series")
    if not isinstance(result.index, pd.DatetimeIndex) or result.index.has_duplicates or result.columns.has_duplicates:
        raise ValueError("alpha output requires a unique DatetimeIndex and unique secid columns")
    dates = panel.index.get_level_values("begin").unique().sort_values()
    names = panel.index.get_level_values("secid").unique().sort_values()
    if len(result.index.difference(dates)) or len(result.columns.difference(names)):
        raise ValueError("alpha output contains dates or securities absent from the input panel")
    result = result.astype(float).reindex(index=dates, columns=names)
    if np.isinf(result.to_numpy()).any():
        raise ValueError("alpha output contains infinity; use NaN to abstain")
    return result
