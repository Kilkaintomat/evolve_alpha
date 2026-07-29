"""Paper-style MDDEW portfolio: 6-quarter rolling calibration, quarterly rebalance.

Each rebalance quarter: per stock take the trailing calib_quarters of its
one-sided mode-B sleeve streams (long-only and short-only signal sims),
assign the direction with the better net Sharpe (eligible if > 0 and the
sleeve actually traded), drop names with shrunk beta > beta_max at the
rebalance date (paper excludes beta > 1, not |beta| > 1), rank the eligible
per side by sleeve max drawdown ascending, take top_n_per_side, equal-weight
across all selected names. During the quarter a stock contributes only its
assigned-direction sleeve stream (the paper's watch-list semantics).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from factor_research.ic_metrics import shrunk_beta
from foundation.market_series import market_return, ruonia_daily_rate
from foundation.scoring import sharpe_from_returns
from foundation.universe import liquid_mask

from .config import TSAlphaConfig

MIN_SLEEVE_BARS = 21          # sleeve must have traded at least this many bars in calib


def _mdd(pnl: pd.Series) -> float:
    path = np.cumprod(1.0 + pnl.fillna(0.0).values)
    if len(path) == 0:
        return float("nan")
    peak = np.maximum.accumulate(path)
    return float((1.0 - path / peak).max())


def sleeve_stats(sleeves: dict[str, dict[str, pd.Series]],
                 calib_dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Per (stock, side): sharpe, mdd, active bars over the calibration window."""
    rows = []
    for sid, sides in sleeves.items():
        for side in ("long", "short"):
            pnl = sides[side].reindex(calib_dates).fillna(0.0)
            active = int((pnl != 0).sum())
            rows.append({"secid": sid, "side": side,
                         "sharpe": float(sharpe_from_returns(pnl.values)),
                         "mdd": _mdd(pnl), "active_bars": active})
    return pd.DataFrame(rows)


def assign_direction(stats: pd.DataFrame) -> pd.DataFrame:
    """One direction per stock: the sleeve with the better Sharpe, if positive."""
    picks = []
    for sid, grp in stats.groupby("secid"):
        grp = grp[grp["active_bars"] >= MIN_SLEEVE_BARS]
        grp = grp[np.isfinite(grp["sharpe"])]
        if grp.empty:
            continue
        best = grp.sort_values("sharpe", ascending=False).iloc[0]
        if best["sharpe"] <= 0:
            continue
        picks.append(best)
    return pd.DataFrame(picks)


def select_book(assigned: pd.DataFrame, betas: pd.Series | None,
                cfg: TSAlphaConfig, *, beta_filter: bool = True
                ) -> dict[str, list[str]]:
    """Top-N per side by sleeve MDD ascending, after the beta > beta_max filter."""
    df = assigned.copy()
    if beta_filter and betas is not None and len(df):
        b = df["secid"].map(betas)
        df = df[~(b > cfg.beta_max)]              # NaN beta passes (paper filters known betas)
    book: dict[str, list[str]] = {}
    for side in ("long", "short"):
        side_df = df[df["side"] == side].sort_values("mdd", ascending=True)
        book[side] = side_df["secid"].head(cfg.top_n_per_side).tolist()
    return book


def mddew_stream(sleeves: dict[str, dict[str, pd.Series]],
                 selections: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Daily portfolio pnl from quarterly selections (equal weight over names).

    selections: rows (quarter, side, secid). Returns a frame with combined
    and per-sleeve daily pnl.
    """
    combined = pd.Series(0.0, index=dates)
    long_leg = pd.Series(0.0, index=dates)
    short_leg = pd.Series(0.0, index=dates)
    periods = dates.to_period("Q").astype(str)
    for q, sel in selections.groupby("quarter"):
        q_dates = dates[periods == q]
        if len(q_dates) == 0:
            continue
        names = [(r["side"], r["secid"]) for _, r in sel.iterrows()]
        if not names:
            continue
        w = 1.0 / len(names)
        q_long = pd.Series(0.0, index=q_dates)
        q_short = pd.Series(0.0, index=q_dates)
        for side, sid in names:
            leg = sleeves[sid][side].reindex(q_dates).fillna(0.0) * w
            if side == "long":
                q_long = q_long.add(leg)
            else:
                q_short = q_short.add(leg)
        long_leg.loc[q_dates] = q_long
        short_leg.loc[q_dates] = q_short
        combined.loc[q_dates] = q_long.add(q_short)
    return pd.DataFrame({"combined": combined, "long": long_leg, "short": short_leg})


def run_portfolio(sleeves: dict[str, dict[str, pd.Series]], panel: pd.DataFrame,
                  dates: pd.DatetimeIndex, cfg: TSAlphaConfig, *,
                  beta_filter: bool = True,
                  rank_by: str = "mdd",
                  both_directions: bool = False
                  ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Quarterly loop; returns (daily streams, selections log)."""
    ret_wide = panel["ret"].unstack("secid")
    beta_wide = shrunk_beta(ret_wide, market_return(panel),
                            window_bars=cfg.beta_window_bars).shift(1)
    periods = pd.PeriodIndex(dates.to_period("Q").unique())
    selections = []
    for q in periods:
        q_dates = dates[dates.to_period("Q") == q]
        calib_periods = pd.period_range(end=q - 1, periods=cfg.calib_quarters, freq="Q")
        calib_dates = dates[dates.to_period("Q").isin(calib_periods)]
        got_quarters = len(pd.PeriodIndex(calib_dates.to_period("Q").unique()))
        if got_quarters < cfg.calib_quarters or len(q_dates) == 0:
            continue
        stats = sleeve_stats(sleeves, calib_dates)
        if both_directions:
            assigned = stats[(stats["active_bars"] >= MIN_SLEEVE_BARS)
                             & (stats["sharpe"] > 0)].copy()
        else:
            assigned = assign_direction(stats)
        if assigned.empty:
            continue
        if rank_by == "sharpe":
            assigned = assigned.assign(mdd=-assigned["sharpe"])  # reuse MDD-asc sort
        rebalance_date = calib_dates[-1]
        betas = (beta_wide.loc[rebalance_date]
                 if rebalance_date in beta_wide.index else None)
        book = select_book(assigned, betas, cfg, beta_filter=beta_filter)
        for side, names in book.items():
            for sid in names:
                selections.append({"quarter": str(q), "side": side, "secid": sid})
    sel_df = pd.DataFrame(selections)
    streams = mddew_stream(sleeves, sel_df, dates) if len(sel_df) else \
        pd.DataFrame({"combined": pd.Series(0.0, index=dates),
                      "long": pd.Series(0.0, index=dates),
                      "short": pd.Series(0.0, index=dates)})
    return streams, sel_df


def benchmarks(panel: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """mcftrr buy-and-hold, RUONIA cash and equal-weight universe daily returns.

    mcftrr is not in the panel's exposed columns (candidate code must not see
    the benchmark), so it comes from panel_loader.load_benchmark.
    """
    from foundation.panel_loader import load_benchmark

    ret_wide = panel["ret"].unstack("secid").reindex(dates)
    mask = liquid_mask(panel).reindex(dates).fillna(False)
    ew = ret_wide.where(mask).mean(axis=1).fillna(0.0)
    ruonia = ruonia_daily_rate(panel).reindex(dates).fillna(0.0)
    level = load_benchmark("train_val_test").reindex(dates).ffill()
    bench = level.pct_change().fillna(0.0)
    return pd.DataFrame({"mcftrr": bench, "ruonia": ruonia, "universe_ew": ew})
