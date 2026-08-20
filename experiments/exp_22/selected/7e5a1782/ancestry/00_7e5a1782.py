from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Structural Trend: 30-day high-recency score to identify momentum
    trend_signal = IMAX(h, 30) / 30.0

    # 2. Microstructure: Capture intraday pressure via Price/VWAP deviation
    pressure = c / vwap.replace(0.0, np.nan)

    # 3. Macro-Conditioning: Trend of Brent oil to identify favorable market regimes
    # Using a 20-day EMA to filter structural macro noise
    brent_trend = EMA(brent.pct_change(), 20)
    regime_mask = (brent_trend > 0).astype(float)

    # 4. Composite signal generation
    # Using rank-based interaction to combine trend and microstructure
    # Multiplied by regime_mask to filter exposure during bearish Brent regimes
    raw_signal = (RANK(trend_signal) - RANK(pressure)) * regime_mask

    # 5. Volatility Normalization: Scaled by 20-day standard deviation
    # Replacing symmetric std with more robust scaling if needed in future, but std is stable here
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaler = 1.0 / (vol + 1e-9)

    # 6. Final signal formation
    # RANK() ensures a stable cross-sectional distribution, followed by a 40-day decay
    # 40-day decay significantly reduces signal turnover compared to 10-day decay
    final_factor = RANK(raw_signal * RANK(vol_scaler))

    return DECAYLINEAR(final_factor, 40)