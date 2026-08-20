from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to construct microstructure signals
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price pressure: (VWAP/Close) - 1
    # Positive values suggest distribution (VWAP > Close), negative suggests accumulation
    price_pressure = (vwap / c) - 1.0
    
    # Calculate abnormal volume as current volume relative to 20-bar moving average
    # High abnormal volume indicates market-moving liquidity events
    avg_vol = EMA(vol, 20)
    abnormal_vol = vol / avg_vol.replace(0, 1.0)
    
    # Combine pressure and volume to highlight liquidity-conditioned price discovery
    # We negate so that high pressure (selling) is ranked lower
    signal = -1.0 * price_pressure * abnormal_vol
    
    # Smooth the resulting factor over 60 bars to reduce turnover and increase signal persistence
    # Using DECAYLINEAR to prioritize more recent information while curbing high-frequency jitter
    smoothed_signal = DECAYLINEAR(signal, 60)
    
    # Cross-sectionally rank to identify names with the most significant liquidity pressure
    # ZSCORE ensures stable tail behavior and is robust to cross-sectional distribution shifts
    return ZSCORE(smoothed_signal)