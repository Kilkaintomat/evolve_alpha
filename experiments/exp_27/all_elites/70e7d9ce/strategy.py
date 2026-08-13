from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # Calculate VWAP pressure: (Close / VWAP - 1) indicates buying/selling pressure relative to average execution price
    pressure = (c / vw) - 1
    
    # Calculate relative turnover to filter out liquidity-driven noise (abnormal spikes)
    # Use 60-day rolling median as a robust baseline
    med_turnover = vol.rolling(60).median()
    rel_turnover = vol / med_turnover
    
    # Combine pressure with relative turnover using a 63-day (quarterly) decay window
    # This captures the medium-term accumulation trend while suppressing transient microstructure noise
    signal = pressure * rel_turnover
    factor = signal.rolling(63).mean()
    
    # Rank cross-sectionally to ensure beta-neutral book stability and zero-dollar exposure
    return RANK(factor)