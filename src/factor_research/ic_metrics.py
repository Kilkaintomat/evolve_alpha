"""Information-coefficient metrics on IMOEX-beta-residual forward returns.

Primary fitness is rank_ic: the mean over bars of the cross-sectional Spearman correlation
between the factor and the residual forward return. Mirrors QuantaAlpha. Also reports ic,
icir, rank_icir, ic_tstat, ic_decay, pos_ic_bars, quantile spread, coverage, and factor
turnover. Computed standalone per factor, with no combiner.
"""
from __future__ import annotations

import pandas as pd


def residualize_returns(returns: pd.DataFrame, imoex: pd.Series, *, window_bars: int = 250) -> pd.DataFrame:
    """Return r - beta * r_imoex using a trailing rolling beta over window_bars, lagged so no look-ahead."""
    raise NotImplementedError("rolling OLS beta vs IMOEX, then subtract beta * imoex return")


def rank_ic(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame) -> float:
    """Mean over bars of cross-sectional Spearman corr(factor, residual forward return)."""
    raise NotImplementedError("groupby begin, Spearman across secid, mean over bars")


def ic_report(
    factor: pd.DataFrame,
    resid_fwd_return: pd.DataFrame,
    *,
    horizons: tuple[int, ...] = (1, 5, 10, 20),
) -> dict[str, float]:
    """Full IC panel: rank_ic, ic, icir, rank_icir, ic_tstat, ic_decay, pos_ic_bars, and more."""
    raise NotImplementedError("compute the per-bar IC series, then aggregate per the metric spec")
