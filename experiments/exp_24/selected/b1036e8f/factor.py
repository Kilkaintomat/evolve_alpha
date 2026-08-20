from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs and derive return-based metrics for stationarity
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Normalized return relative to VWAP
    # Using return-based VWAP deviation to capture execution pressure
    exec_pressure = ZSCORE(ret - (vwap.pct_change(1)))
    
    # 2. Abnormal Volume Ratio
    # Comparing 5-day volume to 60-day median to capture liquidity momentum
    vol_med = vol.rolling(60).median() + 1e-9
    vol_short = vol.rolling(5).mean() + 1e-9
    abnormal_vol = ZSCORE(vol_short / vol_med)
    
    # 3. Regime Filter: EMA-smoothed market volatility normalized momentum
    # Prevents aggressive positioning during high-volatility market regimes
    mkt_vol = EMA(TS_STD(mkt_ret, 60), 20) + 1e-9
    mkt_mom = EMA(mkt_ret, 20)
    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2)
    
    # 4. Signal Synthesis
    # Combine microstructure and liquidity signals before smoothing
    raw_signal = (exec_pressure + abnormal_vol)
    
    # 5. Adaptive Smoothing: 120-bar DecayLinear to balance noise and turnover
    # Shorter window than 504 helps reclaim signal edge in current regimes
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
    
    # Return final cross-sectional rank
    return RANK(smoothed_signal)