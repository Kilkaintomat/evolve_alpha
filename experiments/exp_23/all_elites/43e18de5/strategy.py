from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure: Intraday price pressure (Close vs VWAP)
    # Captures reversion to mean of the day's average trade price
    price_pressure = (close / (vwap + 1e-6)) - 1.0

    # 2. Volatility Damping: Parkinson range with 60-day mean scaling
    # Reduces noise impact in volatile regimes
    prange = (high / (low + 1e-6))
    vol_scale = TS_MEAN(prange, 60)
    damped_pressure = price_pressure / (vol_scale + 1e-6)

    # 3. Liquidity weighting: Volume ratio for signal conviction
    # Signals where price movement is backed by abnormal volume are preferred
    vol_ratio = volume / (TS_MEAN(volume, 20) + 1e-6)
    raw_alpha = damped_pressure * vol_ratio

    # 4. Long-term volatility normalization to improve drawdown consistency
    # Dampens exposure to names with high long-term return dispersion
    vol_norm = 1.0 / (TS_STD(ret, 252) + 1e-6)
    alpha_with_vol = raw_alpha * ZSCORE(vol_norm)

    # 5. Smoothing: Increased window (75) to prioritize stability and reduce turnover
    # This directly targets the turnover penalty by forcing slower signal evolution
    alpha = DECAYLINEAR(alpha_with_vol, 75)

    # 6. Beta-neutralization using 60-day window
    # Isolate idiosyncratic alpha by removing market sensitivity
    beta = REGBETA(ret, mkt, 60)
    factor = alpha - (beta.shift(1) * mkt)

    # 7. Final cross-sectional ranking
    return RANK(factor)