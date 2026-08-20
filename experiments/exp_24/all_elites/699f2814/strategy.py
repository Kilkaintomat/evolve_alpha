from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Price divergence (microstructure pressure): close vs VWAP
    # Captured as the relative difference to assess execution pressure
    div = (c - vwap) / (vwap + 1e-9)

    # 2. Volume-based pressure weight
    # High turnover relative to volume indicates intense liquidity-constrained price discovery
    vol_weight = val / (vol + 1e-9)
    
    # 3. Path quality: Intraday Range Volatility (Parkinson proxy)
    # Measures daily noise and intraday uncertainty
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)

    # 4. Lead-Lag refinement
    # Capture market-lagged reactions to improve signal persistence
    lead_lag = TS_CORR(ret, SHIFT(mkt_ret, 1), 20)

    # Combined signal: Interaction of price divergence, volume intensity, range stability, and lead-lag
    # Standardizing with ZSCORE to ensure stable cross-sectional cross-comparison
    raw_signal = ZSCORE(div * vol_weight * vol_scaler + lead_lag)

    # 5. Apply DECAYLINEAR to smooth the signal and reduce turnover
    # Increased window to 60 bars (from 20) to significantly dampen turnover and improve fitness
    smoothed_factor = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank for long-only book eligibility
    return RANK(smoothed_factor)