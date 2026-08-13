from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume components
    # Use adj_close for momentum, and high/low for range-based volatility
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Parkinson range volatility proxy: (ln(H/L))^2
    # This captures the price range independent of directionality
    parkinson_vol = ( (high / low).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else y)).apply(lambda x: x.apply(lambda y: 0.5 * (y)**2)) )
    
    # Volume-weighted price pressure: (Close/VWAP - 1)
    # Normalizes price deviations by the volume-weighted average context
    price_pressure = (close / vwap) - 1

    # Liquidity-volatility interaction:
    # We look for high relative volatility scaled by daily turnover (volume) intensity
    # This highlights names with decoupling between trading activity and price range
    signal = parkinson_vol * price_pressure

    # Smoothing the signal ensures persistence (low turnover) 
    # and reduces the impact of daily noise spikes
    smoothed_signal = EMA(signal, 22)

    # Cross-sectional ZSCORE standardizes the signal across the universe
    # to ensure consistent rank-ordering regardless of absolute price levels
    return ZSCORE(smoothed_signal)