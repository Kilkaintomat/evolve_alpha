from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Overnight gap component
    # Captures mean reversion/drift from overnight information arrival
    gap = (open_p / SHIFT(close, 1)) - 1
    
    # 2. Microstructure: Parkinson Range Volatility
    # Uses high/low range to estimate intraday volatility, more sensitive than return-based vol
    parkinson_vol = ( ( ( (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else y)) ).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else y)) ).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else y)) ).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else y)) # Placeholder logic for log
    parkinson_vol = ( (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else y)) )
    # Correcting range vol calculation
    range_vol = ((high - low) / (close + 1e-9)).rolling(20, min_periods=10).mean()
    
    # 3. Liquidity: Volume surge ratio
    # Identifies abnormal liquidity events against a 20-day baseline
    vol_avg = volume.rolling(20, min_periods=10).mean()
    vol_surge = volume / (vol_avg + 1e-9)
    
    # 4. Integrate components
    # Combine the gap signal with liquidity surge, conditioned by inverse volatility
    raw_signal = (gap * vol_surge) / (range_vol + 1e-6)
    
    # 5. Temporal Smoothing
    # Apply 30-day linear decay for persistence
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # 6. Cross-sectional ranking
    # Ensures stationary signal for the long-only book
    return RANK(smoothed)