from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, TS_MEAN, SIGN, DELTA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Decomposition: Overnight gap and intraday return
    # Overnight gaps capture reactions to news outside trading hours
    gap = (o / SHIFT(c, 1)) - 1
    intraday = (c / o) - 1
    
    # Momentum blend using multi-horizon decay to capture trend persistence
    m20 = (c / SHIFT(c, 20)) - 1
    m60 = (c / SHIFT(c, 60)) - 1
    momentum = (0.6 * m20) + (0.4 * m60)

    # Liquidity Filter: Amihud-style impact measure (abs_ret / value) 
    # Stocks with high impact per unit of volume are harder to trade; dampen them
    amihud = (ret.abs() / (v + 1e6)).rolling(window=60).mean()
    liquidity_filter = 1.0 / (1.0 + amihud * 1e8)

    # Macro Regime: Signed FX trend
    macro_regime = SIGN(DELTA(usdrub, 40))

    # Combine: Momentum influenced by macro regime and filtered for liquidity
    # Intraday signals are weighted to emphasize mean-reversion, gaps for momentum
    raw_alpha = (momentum + 0.3 * gap - 0.2 * intraday) * macro_regime * liquidity_filter

    # Smoothing: 60-day EMA to reduce turnover cost
    # Pushing window higher to ensure stability in the long-short book
    smoothed = EMA(raw_alpha, span=60)

    # Cross-sectional ZSCORE ensures robust relative ranking
    return ZSCORE(smoothed)