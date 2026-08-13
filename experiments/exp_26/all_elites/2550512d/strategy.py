from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume fields, unstacking to (begin, secid)
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # VWAP pressure: how far price deviates from volume-weighted average
    # Represents liquidity-based divergence that momentum models often ignore
    vwap_pressure = (close - vwap) / close
    
    # Trend component: 40-bar trend to capture medium-term dynamics
    # SLOPE_T is more robust than simple return for trend direction
    trend = SLOPE_T(close, 40)
    
    # Combine trend and pressure with a turnover-based dampener
    # This forces the signal to be more reactive when turnover is low
    # and stabilizes it when participation is high
    raw_signal = (trend * 0.7) + (vwap_pressure * 0.3)
    smoothed_signal = EMA(raw_signal, 20)
    
    # Apply turnover scaling to penalize erratic signals in illiquid names
    # Using ZSCORE ensures the factor is cross-sectionally stable
    final_factor = ZSCORE(smoothed_signal / (EMA(turnover, 20) + 1e-6))
    
    return final_factor