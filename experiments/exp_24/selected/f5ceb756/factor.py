from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs, focusing on daily returns and market-neutrality
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-neutral alpha decomposition: estimate beta and remove market exposure
    # This isolates stock-specific skill from market-wide index moves
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_ret = ret - beta.shift(1) * mkt_ret

    # 2. Execution pressure: using returns to ensure stationarity
    # Measures if the stock is closing stronger or weaker than its VWAP, normalized by vol
    exec_pressure = (c - vwap) / (c + 1e-9)

    # 3. Overnight gap return (news-driven bias)
    # Using log returns to keep the signal bounded and stationary
    prev_close = c.shift(1)
    gap_return = np.log((o + 1e-9) / (prev_close + 1e-9))

    # 4. Liquidity-weighted impact bias
    # High turnover relative to value suggests lower execution cost, improving alpha persistence
    impact_bias = (val / (v + 1e-9)) / (c + 1e-9)

    # Combine signals into a cross-sectional alpha-factor
    # We utilize ZSCORE to ensure individual components contribute fairly
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(gap_return) - ZSCORE(impact_bias)

    # 5. Adaptive Smoothing (60-day DECAYLINEAR)
    # Shorter window than original to improve responsiveness and reduce turnover penalty
    smoothed_alpha = DECAYLINEAR(raw_signal, 60)

    # Incorporate the beta-residual component to amplify signals that deviate from market beta
    final_factor = smoothed_alpha + 0.5 * ZSCORE(alpha_ret)

    # Final cross-sectional rank for long-only book eligibility
    return RANK(final_factor)