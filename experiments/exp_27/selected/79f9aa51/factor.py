from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily computation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap: Captures microstructure shifts independent of intraday slippage
    # Using open relative to previous close to capture overnight information flow
    overnight_gap = (open_p / close.shift(1)) - 1
    
    # 2. Robust Abnormal Volume: Median-based filter for institutional flow
    # Median is less sensitive to extreme spikes than the arithmetic mean
    vol_median60 = volume.rolling(60).median()
    abnormal_vol = volume / (vol_median60 + 1e-9)
    
    # 3. Price Pressure: Intraday trend normalized by the daily range
    # Captures mean-reversion tendencies within the daily price discovery process
    price_pressure = (close - open_p) / ((high - low) + 1e-12)
    
    # 4. Parkinson Volatility: Microstructure noise estimate
    # Range-based volatility is more stable than close-to-close volatility
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(60).mean().pow(0.5) + 1e-9
    
    # 5. Composite Alpha Construction: Integration of gap, volume, and pressure
    # Combining components with abnormal volume modulation to emphasize high-conviction moves
    # Normalized by Parkinson vol to stabilize the cross-sectional ranking
    raw_signal = (overnight_gap + (price_pressure * abnormal_vol)) / vol_adj
    
    # 6. Temporal smoothing: EMA(63) aligns with quarterly cycles and reduces churn
    # Higher span (63) is chosen to lower turnover regularizer penalty
    smoothed = EMA(raw_signal, span=63)
    
    # Final cross-sectional ranking
    # ZSCORE ensures a robust, centered distribution for beta-neutral projection
    return ZSCORE(RANK(smoothed))