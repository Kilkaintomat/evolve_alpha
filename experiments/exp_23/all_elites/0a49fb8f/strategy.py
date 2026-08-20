from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Multi-scale blend to capture both trend and reversal
    # 60-day window for trend, 10-day for reversal helps filter noise while retaining alpha
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid_ret, 60) - 0.5 * DECAYLINEAR(resid_ret, 10)

    # 2. Institutional Flow: VWAP divergence as microstructure alpha
    # Scaled by cross-sectional liquidity rank to ensure institutional focus
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    flow = vwap_div * RANK(val)

    # 3. Volatility-of-Volatility: Penalizing lottery-like dispersion shifts
    # High TS_STD of Parkinson range indicates unstable, lottery-prone price action
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_of_vol = TS_STD(park, 20)

    # 4. Composite Alpha Construction
    # Combine momentum with flow and dampen by vol-of-vol, adjusting flow weight by recent liquidity
    # A dynamic weight based on liquidity dispersion would be an improvement in future iterations
    raw_signal = (mom - 0.2 * flow) / (vol_of_vol + 1e-6)

    # 5. Signal Smoothing: EMA to stabilize ranking and reduce annual turnover
    # A 10-bar EMA provides a better balance for the information decay horizon (11-bar)
    smoothed_signal = EMA(raw_signal, 10)

    # 6. Final cross-sectional normalization
    # Using RANK to ensure robust, bounded inputs for the long-only book, preventing extreme outliers
    return RANK(smoothed_signal)