"""Champion report: keep the existing portfolio metrics, adapted, computed at the end.

Reuses foundation.scoring (sharpe_from_returns, calmar_from_path) on the cross-sectional
long-short return series, exactly as the pairs pipeline did on its aggregate series. The
metric functions are domain-agnostic over a return series, so only the input changes.
Adds Deflated Sharpe and PBO for multiple-testing control.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.scoring import calmar_from_path, sharpe_from_returns

log = logging.getLogger(__name__)

_ANNUAL_DAYS = 252


def champion_report(
    ls_returns: pd.Series,
    *,
    panel: pd.DataFrame | None = None,
    market: pd.Series | None = None,
    benchmark: pd.Series | None = None,
    turnover: pd.Series | None = None,
    n_trials: int = 1,
    pbo: float | None = None,
    annual_days: int = _ANNUAL_DAYS,
    plots_dir: str | Path | None = None,
) -> dict[str, float]:
    """Portfolio metric card on the long-short return series.

    Sharpe and Calmar reuse foundation.scoring verbatim. All other metrics are
    implemented natively; no alphalens or empyrical.

    Args:
        ls_returns: per-bar long-short net return series.
        panel: optional panel DataFrame; used only to derive market if market is None.
        market: optional per-bar market return Series for realized-beta computation.
        benchmark: optional per-bar benchmark return Series; used for return_vs_benchmark.
        turnover: optional per-bar turnover Series; mean is reported.
        n_trials: number of strategies evaluated (for DSR).
        pbo: precomputed PBO value; passed through without recomputation.
        annual_days: trading days per year.
        plots_dir: if given, write equity_curve.png, drawdown.png, yearly_bars.png.

    Returns:
        Flat dict of named metrics.
    """
    from factor_research.pool import deflated_sharpe as _dsr

    ret = ls_returns.fillna(0.0)
    equity = (1.0 + ret).cumprod()
    from foundation.trading_calendar import metric_observations
    observed = metric_observations(ret)

    report: dict[str, float] = {
        "sharpe": sharpe_from_returns(observed.values, annual_days=annual_days),
        "calmar": calmar_from_path(equity.values, annual_days=annual_days),
    }

    # Max drawdown (positive magnitude)
    peak = equity.cummax()
    dd = (equity - peak) / peak
    report["max_drawdown"] = float(abs(dd.min()))

    # CAGR
    t = len(ret)
    final = float(equity.iloc[-1]) if len(equity) else 1.0
    report["cagr"] = float(final ** (annual_days / t) - 1.0) if t > 0 and final > 0 else float("nan")

    # Net PnL (total cumulative return)
    report["net_pnl"] = float(final - 1.0) if len(equity) else float("nan")

    # Sortino
    downside = observed[observed < 0.0]
    if len(downside) >= 2 and float(downside.std(ddof=1)) > 1e-12:
        downside_std = float(downside.std(ddof=1))
        report["sortino"] = float(observed.mean() / downside_std * np.sqrt(annual_days))
    else:
        report["sortino"] = float("nan")

    # Hit rate: fraction of active bars (|ret| > 0) where ret > 0
    active = observed[observed != 0.0]
    report["hit_rate"] = float((active > 0.0).mean()) if len(active) else float("nan")

    # Turnover mean
    if turnover is not None:
        report["turnover"] = float(turnover.mean())
    else:
        report["turnover"] = float("nan")

    # Realized beta (OLS slope of ls_returns on market)
    mkt = _resolve_market(market, panel)
    if mkt is not None:
        report["realized_beta"] = _ols_beta(observed, mkt)
    else:
        report["realized_beta"] = float("nan")

    # Return vs benchmark (CAGR difference)
    if benchmark is not None:
        bm_ret = benchmark.reindex(ret.index).fillna(0.0)
        bm_equity = (1.0 + bm_ret).cumprod()
        bm_t = len(bm_ret)
        bm_final = float(bm_equity.iloc[-1]) if len(bm_equity) else 1.0
        bm_cagr = float(bm_final ** (annual_days / bm_t) - 1.0) if bm_t > 0 and bm_final > 0 else float("nan")
        report["return_vs_benchmark"] = report["cagr"] - bm_cagr if np.isfinite(bm_cagr) else float("nan")
        report["benchmark_source"] = float("nan")   # str not supported in dict[str, float]
    else:
        report["return_vs_benchmark"] = float("nan")

    # Deflated Sharpe
    report["deflated_sharpe"] = _dsr(observed.values, n_trials=n_trials, annual_days=annual_days)

    # PBO pass-through
    report["pbo"] = float(pbo) if pbo is not None else float("nan")

    # Optional plots
    if plots_dir is not None:
        _save_plots(ret, equity, dd, plots_dir)

    return report


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _resolve_market(
    market: pd.Series | None,
    panel: pd.DataFrame | None,
) -> pd.Series | None:
    """Return a market-return Series from whichever source is available."""
    if market is not None:
        return market
    if panel is not None:
        try:
            from foundation.market_series import market_return
            return market_return(panel)
        except Exception as exc:
            log.warning("champion_report: could not derive market from panel: %s", exc)
    return None


def _ols_beta(y: pd.Series, x: pd.Series) -> float:
    """OLS slope of y on x (per-bar, no intercept stabilisation needed)."""
    x_a, y_a = x.align(y, join="inner")
    xv = x_a.fillna(0.0).values.astype(float)
    yv = y_a.fillna(0.0).values.astype(float)
    if len(xv) < 5:
        return float("nan")
    xvar = float(xv.var())
    if xvar < 1e-14:
        return float("nan")
    return float(np.cov(xv, yv, ddof=1)[0, 1] / xvar)


def _save_plots(
    ret: pd.Series,
    equity: pd.Series,
    drawdown: pd.Series,
    plots_dir: str | Path,
) -> None:
    """Save equity_curve.png, drawdown.png, yearly_bars.png to plots_dir."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # type: ignore[import-untyped]

    out = Path(plots_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Equity curve
    fig, ax = plt.subplots(figsize=(10, 4))
    equity.plot(ax=ax, title="Equity Curve")
    ax.set_ylabel("Cumulative value")
    fig.tight_layout()
    fig.savefig(out / "equity_curve.png", dpi=100)
    plt.close(fig)

    # Drawdown
    fig, ax = plt.subplots(figsize=(10, 3))
    drawdown.plot(ax=ax, color="red", title="Drawdown")
    ax.set_ylabel("Drawdown")
    fig.tight_layout()
    fig.savefig(out / "drawdown.png", dpi=100)
    plt.close(fig)

    # Yearly bars
    if isinstance(ret.index, pd.DatetimeIndex):
        yearly = ret.groupby(ret.index.year).sum()
    else:
        # Try converting index level
        try:
            idx = pd.DatetimeIndex(ret.index)
            yearly = ret.groupby(idx.year).sum()
        except Exception:
            yearly = pd.Series(dtype=float)

    if len(yearly):
        fig, ax = plt.subplots(figsize=(10, 3))
        colors = ["steelblue" if v >= 0 else "tomato" for v in yearly.values]
        yearly.plot(kind="bar", ax=ax, color=colors, title="Yearly PnL")
        ax.set_ylabel("Return")
        fig.tight_layout()
        fig.savefig(out / "yearly_bars.png", dpi=100)
        plt.close(fig)
