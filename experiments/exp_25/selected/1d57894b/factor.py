from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price, volume, and return data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: deviation from VWAP represents liquidity imbalance
    # Normalize by price to get unit-independent pressure signal
    pressure = (c - v) / c
    
    # 2. Path quality: normalize by 20-bar rolling volatility
    # This penalizes highly volatile, noisy names which lead to large drawdowns
    pressure_adj = pressure / TS_STD(r, 20).replace(0, 1.0)
    
    # 3. Short-term reversal: add 5-day momentum-flip component
    # Helps offset the potential noise in raw pressure metrics
    reversal = -1.0 * (r.rolling(5).apply(lambda x: (x.iloc[-1] / x.iloc[0]) - 1.0))
    
    # 4. Integrate signals: Combine pressure of price-VWAP and reversal
    # Use a weighted blend to maintain style orthogonality
    combined_signal = ZSCORE(pressure_adj) + 0.5 * ZSCORE(reversal)
    
    # 5. Smoothing: Apply moderate EMA to stabilize rankings
    # This balances the decay horizon (too-slow vs too-fast) to maintain signal edge
    smoothed_signal = EMA(combined_signal, 20)
    
    # Return the ranked cross-sectional factor
    # Force ZSCORE to ensure distribution consistency across the cross-section
    return RANK(ZSCORE(smoothed_signal))