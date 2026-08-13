from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price, volume, and turnover components
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Parkinson volatility proxy: (ln(H/L))^2
    # Measures intraday price range which reflects microstructure friction
    parkinson_vol = (np.log(high / low) ** 2)
    
    # Volume-weighted price pressure: (Close/VWAP - 1)
    # Captures institutional liquidity pressure during the day
    price_pressure = (close / vwap) - 1

    # Combine volatility and pressure to identify abnormal flow regimes
    # Use volume as a scaling factor to prioritize higher confidence trades
    raw_signal = (parkinson_vol * price_pressure * volume)

    # Smoothing the signal ensures persistence (reduced churn)
    # Using a 60-day EMA window to lower annual turnover below the penalty threshold
    smoothed_signal = EMA(raw_signal, 60)

    # Cross-sectional ZSCORE standardizes the signal across the universe
    # This ensures consistent rank-ordering for the beta-neutral book projection
    return ZSCORE(smoothed_signal)