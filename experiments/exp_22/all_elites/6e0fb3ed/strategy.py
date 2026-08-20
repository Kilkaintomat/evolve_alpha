from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Trend Quality: R-Squared of price over 30 days
    # Measures linearity of the trend, capturing structural momentum
    trend = RSQUARE_T(close, 30)

    # 2. Abnormal Volume: Scaling factor for liquid trends
    # Volume / 20-day EMA of volume captures liquidity-fueled moves
    vol_ma = EMA(vol, 20)
    abnormal_vol = vol / (vol_ma + 1e-9)

    # 3. Parkinson Volatility: Capture range-based risk
    # Provides a more sensitive measure of intraday volatility than standard deviation
    parkinson = np.log(high / low)**2 / (4 * np.log(2))
    vol_damp = EMA(parkinson, 20).replace(0, np.nan)**0.5

    # 4. Composite signal creation & normalization
    # Combine trend quality with liquidity, then dampen by intraday volatility range.
    # Using ZSCORE to ensure cross-sectional comparability.
    raw_signal = ZSCORE((trend * abnormal_vol) / (vol_damp + 1e-9))

    # 5. Decay-smoothing: Use 10-bar EMA to improve signal freshness.
    # This addresses the high autocorrelation observed in the R-squared base mechanism.
    return EMA(raw_signal, 10)