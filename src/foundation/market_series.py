"""Market-return provider for beta residualization.

One source of truth for the market series used to clean returns of market beta. It is shared
by scripts/build_panel.py (which precomputes the panel ``mkt_ret`` column from IMOEX) and by
the evolution scorer / backtest (which read it back). The default provider is the real IMOEX
price index fetched from MOEX ISS; alternatives cover the total-return index, a synthetic
equal-weight panel index, and a no-cleaning mode.
"""
from __future__ import annotations

import os

import pandas as pd

DEFAULT_PROVIDER = os.environ.get("ALPHA_MARKET_PROVIDER", "imoex")

_NO_CLEAN = {"noresid", "raw", "none", "off", "0", "false", "no"}


def market_clean_enabled(mode: str | None = None) -> bool:
    """Whether returns are cleaned of market beta (residualized) throughout the pipeline.

    Controlled by env ALPHA_MARKET_CLEAN (default "resid"). Set it to "noresid" (raw/none/off
    also accepted) to score both the IC diagnostics and the long-short portfolio on raw
    returns, letting the dollar-neutral long-short construction supply market-neutrality
    instead. The switch is global so evolution and the champion stay consistent: either every
    stage cleans against IMOEX, or none does.
    """
    mode = mode if mode is not None else os.environ.get("ALPHA_MARKET_CLEAN", "resid")
    return str(mode).strip().lower() not in _NO_CLEAN


def market_return(panel: pd.DataFrame, *, provider: str | None = None) -> pd.Series:
    """Return a daily market-return Series indexed by the panel's unique ``begin``.

    provider:
      imoex        real IMOEX price-index return (default; report spec)
      mcftrr       total-return index return
      synthetic_ew cross-sectional equal-weight mean of per-stock returns
      none         zeros; residualization becomes identity (raw-return mode)
    """
    provider = provider or DEFAULT_PROVIDER

    if provider == "synthetic_ew":
        return panel["ret"].groupby(level="begin").mean().sort_index()

    if provider == "none":
        idx = panel.index.get_level_values("begin").unique().sort_values()
        return pd.Series(0.0, index=idx)

    if provider == "imoex" and "mkt_ret" in panel.columns:
        return panel["mkt_ret"].groupby(level="begin").first().sort_index()

    col = {"imoex": "imoex", "mcftrr": "mcftrr"}.get(provider)
    if col is None:
        raise ValueError(f"unknown market provider {provider!r}")
    if col not in panel.columns:
        raise KeyError(f"panel has no {col!r} column for provider {provider!r}")
    level = panel[col].groupby(level="begin").first().sort_index()
    return level.pct_change()
