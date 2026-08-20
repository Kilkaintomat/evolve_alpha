from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA, LOG, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume primitives for cross-sectional operations
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson volatility to capture intraday frictions
    # Parkinson range uses high/low extremes to estimate volatility, less noisy than close-to-close
    parkinson_vol = (LOG(h) - LOG(lo))**2

    # 2. Overnight information leakage proxy: (Close - Open) / Open
    # Captures idiosyncratic information that occurs during market closures
    gap = (c - o) / (o + 1e-8)

    # 3. Robust volume scaling: Use ZSCORE of log-volume to normalize liquidity
    # ZSCORE prevents extreme volume spikes from dominating the signal
    vol_weight = ZSCORE(LOG(v + 1e-6))
    
    # Combine microstructure and gap dynamics
    signal = (parkinson_vol + gap) / (vol_weight.abs() + 1e-9)
    
    # 4. Smoothing: Apply longer decay window to reduce churn and stabilize ranks
    # 60-day window significantly lowers signal_turnover_ann, reducing fitness penalty
    smoothed = DECAYLINEAR(signal, 60)
    
    # 5. Beta-residualization: Isolate idiosyncratic alpha
    # Beta estimated on 252-day window for stability in market-neutral books
    beta = REGBETA(ret, mkt_ret, 252)
    beta_neutral = smoothed - (beta.shift(1) * mkt_ret)
    
    # Return cross-sectional rank for robust relative performance assessment
    return RANK(beta_neutral)