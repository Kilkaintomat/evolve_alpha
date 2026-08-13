from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Microstructure: VWAP-to-Close pressure measures intraday exhaustion.
    # Using relative difference to ensure scale-invariance across security sizes.
    vwap_pressure = (c - vwap) / (c + 1e-9)
    
    # Abnormal Turnover: Identify liquidity accumulation/distribution.
    # 60-day window provides a stable benchmark for 'normal' liquidity flows.
    avg_turnover = TS_SUM(turnover, 60) / 60
    abnormal_vol = turnover / (avg_turnover + 1e-9)
    
    # Combine microstructure and liquidity signals into a single ranking metric.
    # We prioritize stocks where VWAP pressure is low (exhaustion) and liquidity is rising.
    raw_signal = -RANK(vwap_pressure) + RANK(abnormal_vol)
    
    # Apply EMA smoothing to reduce daily rank volatility and improve stability.
    # A 20-day span balances signal responsiveness with turnover reduction.
    smoothed_signal = EMA(raw_signal, span=20)
    
    # Return the final cross-sectional rank for the beta-neutral book construction.
    return RANK(smoothed_signal)