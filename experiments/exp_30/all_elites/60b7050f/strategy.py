from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Beta-neutralization to isolate idiosyncratic alpha
    # Using 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # Microstructure: Overnight sentiment and intraday liquidity pressure
    # Intraday pressure (c/v-1) captures mean-reverting liquidity frictions
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1

    # Parkinson volatility: (High/Low) range captures true underlying risk
    # This dampens signals in high-volatility, noisy regimes
    parkinson = (h / (l + 1e-6)).rolling(60).mean()

    # Price-volume interplay: identify trend exhaustion via divergence
    pv_corr = TS_CORR(v, SHIFT(c, 5), 60)

    # Combine idiosyncratic residual returns with microstructure frictions
    # Normalize by Parkinson volatility to prioritize stable regimes
    # Alpha = (Resi - Gap - Pressure + Corr) / Vol
    raw_alpha = (resi_ret - (0.2 * overnight_ret) - (0.3 * intraday_pressure) + (0.1 * pv_corr)) / (parkinson + 1e-6)

    # Smoothing with a 60-bar decay to improve turnover and persistence
    # This stabilizes the ranking and reduces unnecessary trade execution
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # Cross-sectional normalization for robust ranking
    return ZSCORE(smoothed_alpha)