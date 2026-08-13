from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Flow Proxy: Shortened 15-day return-turnover correlation for agility
    flow = ZSCORE(CORR(ret, val, 15))

    # 2. VWAP Pressure: Microstructure friction measure
    pressure = (close - vwap) / (close + 1e-9)

    # 3. Trend Quality: Parkinson range volatility adjustment
    # Normalizes flow by the range-based trend quality/volatility
    range_vol = (np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    trend_quality = 1 / (range_vol.rolling(20).mean() + 1e-9)

    # 4. Non-linear Interaction: Condition flow on pressure sign
    # Only prioritize flow where it aligns with intraday microstructure pressure direction
    # This interaction reduces noise by filtering for directional regime persistence
    interaction = flow * np.sign(pressure)

    # 5. Composite Signal: Apply trend quality scaling
    # Scaling the interaction by trend quality penalizes noisy/volatile regimes
    raw_signal = interaction * ZSCORE(trend_quality)

    # 6. Temporal Smoothing: 20-bar decay (reduced from 40 for agility)
    # Balances signal responsiveness and the turnover regularizer cost
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional ranking for stability
    return ZSCORE(RANK(smoothed))