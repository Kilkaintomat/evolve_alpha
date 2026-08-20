from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # Beta-residualization to focus on idiosyncratic alpha
    # Using 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # Intraday microstructure components:
    # 1. Overnight gap: measures overnight sentiment.
    # 2. VWAP pressure: measures liquidity discrepancy between volume-weighted and last trade price.
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1

    # Price-volume interplay (Parent 2 concept):
    # Captures correlation between VWAP and price to identify potential trend exhaustion.
    pv_corr = TS_CORR(v, SHIFT(c, 5), 60)

    # Combined idiosyncratic signal with microstructure pressure and volume context
    # Negative weighting on pressure to capture mean reversion in liquidity-constrained stocks
    raw_alpha = resi_ret - (0.3 * overnight_ret) - (0.4 * intraday_pressure) + (0.2 * pv_corr)

    # Smoothing with a 60-bar decay to improve recency/turnover trade-off,
    # stabilizing the high churn observed in previous iterations.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # Cross-sectional normalization to ensure the ranking is robust
    # and centered across the liquid universe.
    return ZSCORE(smoothed_alpha)