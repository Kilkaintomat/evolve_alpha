from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT, ZSCORE, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = SHIFT(close, 1)

    # 1. Price-Volume Interaction: VWAP Pressure
    vwap_pressure = ZSCORE((close / (vwap + 1e-9)) - 1)

    # 2. Liquidity Intensity: Volume vs 60-day trend
    avg_vol = TS_MEAN(vol, 60)
    rel_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # 3. Overnight Gap: Sentiment reversal
    gap = ZSCORE((open_p - close_lag) / (close_lag + 1e-9))
    
    # 4. Momentum anchor: 20-60 day decay linear trend
    # This adds a persistent trend signal to the short-term microstructure signals
    trend = DECAYLINEAR((close / SHIFT(close, 20)) - 1, 40)

    # 5. Composite signal combined with volatility management
    # Volatility filter to penalize signal strength in high-variance regimes (using 20-day std)
    raw_signal = (vwap_pressure + rel_vol + gap + trend)
    vol_filter = 1.0 / (TS_STD(close, 20) + 1e-9)
    
    # Apply volatility filter and smooth with a longer EMA to reduce turnover
    smoothed = EMA(raw_signal * ZSCORE(vol_filter), span=60)

    # 6. Final cross-sectional normalization
    return ZSCORE(smoothed)