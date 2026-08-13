from __future__ import annotations
import pandas as pd
from helper import TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract liquidity and pricing data for cross-sectional analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate relative price deviation from the volume-weighted average price (VWAP)
    # This captures short-term institutional liquidity pressure
    pressure = (c - vwap) / (c + 1e-9)
    
    # Weight the pressure by volume to prioritize larger flow imbalances
    # Normalize by the trailing 60-bar standard deviation to ensure cross-sectional comparability
    vol_std = TS_STD(pressure, 60)
    signal = (pressure * vol) / (vol_std + 1e-9)
    
    # Apply exponential decay to stabilize the signal and reduce turnover costs
    # The resulting factor represents persistent liquidity-driven price bias
    return EMA(signal, 60)