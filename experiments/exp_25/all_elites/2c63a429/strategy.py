from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure pressure: daily price deviation from VWAP
    # Captured as mean reversion against transaction-weighted liquidity
    pressure = (close / vwap) - 1.0

    # 2. Liquidity friction proxy: Amihud-like measure
    # Captures price impact per unit of trading volume as a measure of liquidity risk premium
    amihud = abs(ret) / (turnover + 1e-9)

    # 3. Volatility normalization: Parkinson range volatility
    # Standardizes the liquidity signal against intraday price range to identify regime-shifts
    parkinson = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = parkinson.rolling(window=20).mean()

    # 4. Composite signal combining pressure and liquidity-adjusted volatility
    # Helps isolate names with abnormal price impact or liquidity-driven mispricing
    raw_alpha = pressure * (amihud / (vol_smooth + 1e-9))

    # 5. Smoothing via DECAYLINEAR to reduce churn and improve stability
    # 60-bar window targets significant reduction in annual turnover costs and improves persistence
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # 6. Final RANK cross-sectional transformation for a stable alpha factor
    # Normalization ensures the factor remains within predictable bounds for book ranking
    return RANK(smoothed_alpha)