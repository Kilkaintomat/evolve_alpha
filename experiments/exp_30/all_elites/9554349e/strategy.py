from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate beta-residual returns to focus on idiosyncratic performance
    # Estimating beta with 250 bars to align with liquidity and history constraints
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Capture liquidity pressure: VWAP vs Close divergence
    # Positive value indicates buying pressure relative to average execution price
    vwap_pressure = (c / v) - 1

    # Capture overnight gap reversion
    # Reversing the gap captures short-term microstructure mean-reversion
    prev_c = SHIFT(adj_c, 1)
    overnight_gap = (open_p - prev_c) / prev_c

    # Combine idiosyncratic return, liquidity pressure, and gap reversion
    # Assigning weights based on microstructure anomaly strength
    raw_signal = (0.5 * res_ret) - (0.3 * vwap_pressure) - (0.2 * overnight_gap)

    # Apply DECAYLINEAR to reduce signal volatility and turnover
    # 40-bar window provides a stable balance between signal decay and responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional normalization to ensure stable ranking across names
    return ZSCORE(smoothed_signal)