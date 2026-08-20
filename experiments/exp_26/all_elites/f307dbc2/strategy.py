from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data to maintain cross-sectional consistency
    ret = panel['ret'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures mean reversion pressure relative to institutional execution volume
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # 60d EMA provides a persistent medium-term trend signal
    trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)
    
    # 3. Dynamic Range-based Risk Scaling
    # Parkinson range volatility captures intraday price discovery better than time-series std
    # Log-squared range is used as a robust proxy for daily price variability
    parkinson_vol = np.sqrt((np.log(high / (low + 1e-9))**2).rolling(20).mean())
    risk_gate = 1.0 / (1.0 + parkinson_vol)
    
    # 4. Signal Synthesis: Combine components, applying non-linear scaling
    # We emphasize reversal in pressure and trend following conviction
    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
    
    # 5. Smoothing to reduce turnover
    # Use DECAYLINEAR(40) to weight recent information more heavily while reducing erratic flips
    smoothed_signal = DECAYLINEAR(raw_signal, 40)
    
    # 6. Final Normalization for beta-neutral book stability
    return ZSCORE(smoothed_signal)