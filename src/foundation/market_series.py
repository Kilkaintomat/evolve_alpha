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


def target_mode(mode: str | None = None) -> str:
    """IC-target cleaning mode, env ALPHA_TARGET_MODE (default "market").

    market        legacy behaviour: beta-residual vs the market if ALPHA_MARKET_CLEAN
                  allows it, raw returns otherwise;
    ruonia_excess forward returns in excess of the RUONIA cash rate (exp_13 contour:
                  the benchmark to beat is cash, not the index). Note the daily rate is
                  constant across names, so ALL cross-sectional correlations — Spearman
                  (rank) AND Pearson — are exactly invariant versus the raw-return mode:
                  the per-day constant shift cancels under per-day centering (verified
                  numerically, stat-tests audit 2026-07-17 item 1; regression test
                  tests/test_stat_audit_ruonia.py). What shifts are the return-LEVEL
                  statistics along time — per-name mean returns, book PnL, Sharpe/DSR
                  of book series — which is the point of the cash benchmark.
    """
    mode = mode if mode is not None else os.environ.get("ALPHA_TARGET_MODE", "market")
    mode = str(mode).strip().lower()
    if mode not in ("market", "ruonia_excess"):
        raise ValueError(f"unknown ALPHA_TARGET_MODE {mode!r}")
    return mode


def ruonia_daily_rate(panel: pd.DataFrame) -> pd.Series:
    """Per-bar RUONIA accrual fraction (rate%/100 * calendar_days/365), tz_sim convention.

    calendar_days считается дробным (elapsed seconds / 86400): на дневной панели значения
    совпадают с прежними целыми днями, на часовой панели контура intraday_hour ставка
    начисляется по фактическому времени между барами, а не «день за бар».
    """
    ruonia = panel["ruonia"].groupby(level="begin").first().sort_index().ffill()
    cal_days = (ruonia.index.to_series().diff().dt.total_seconds() / 86400.0).fillna(0.0)
    return (ruonia.fillna(0.0) / 100.0 * cal_days / 365.0).rename("ruonia_daily")


def ic_target(ret_wide: pd.DataFrame, panel: pd.DataFrame, *,
              beta_window_bars: int = 250, clean_mode: str | None = None,
              mode: str | None = None) -> pd.DataFrame:
    """Forward-return target for IC diagnostics under the configured cleaning mode.

    Single entry point for validate.py / run_stage2.py / run_stage3.py so evolution,
    the gates and the combiner always agree on what a factor is asked to predict.
    """
    from factor_research.ic_metrics import residualize_returns  # local: avoid cycle

    if target_mode(mode) == "ruonia_excess":
        return ret_wide.sub(ruonia_daily_rate(panel).reindex(ret_wide.index), axis=0)
    if market_clean_enabled(clean_mode):
        return residualize_returns(ret_wide, market_return(panel),
                                   window_bars=beta_window_bars)
    return ret_wide
