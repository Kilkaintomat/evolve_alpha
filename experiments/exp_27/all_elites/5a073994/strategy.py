from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for intraday analysis
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    # Calculate Parkinson volatility for dynamic normalization (High/Low range)
    parkinson_vol = EMA((h / (l + 1e-9)), 20)
    # Compute price pressure: intraday wick ratio normalized by volatility
    price_pressure = ((o - c) / (h - l + 1e-9)) / parkinson_vol
    # Calculate abnormal volume to proxy institutional flow
    # Ratio of current volume to 60-bar historical mean
    abnormal_vol = vol / TS_MEAN(vol, 60)
    # Interaction: scale pressure by abnormal volume and condition on USDRUB trend
    # USDRUB trend (20-day) provides macro-regime context for the reversal signal
    macro_trend = usdrub / TS_MEAN(usdrub, 20)
    signal = price_pressure * abnormal_vol * macro_trend
    # Apply decay-weighted smoothing to reduce turnover and increase signal persistence
    # This mitigates the excessive noise seen in high-churn signals
    smoothed_signal = DECAYLINEAR(signal, 5)
    return RANK(smoothed_signal)