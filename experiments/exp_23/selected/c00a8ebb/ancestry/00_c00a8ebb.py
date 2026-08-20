from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map core market data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Improved Gap Alpha: Volume-weighted overnight conviction
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    # Normalize volume by 20-day mean to isolate significant overnight events
    rel_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE(ovn_ret * rel_vol)
    
    # 2. Residual Momentum: 40-day window for optimal responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid, 40)
    # Suppress crowding by penalizing high-liquidity beta sensitivity
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    mom = mom * (1.0 - 0.5 * RANK(liq_beta))
    
    # 3. Robust Regime Modulation: Non-linear Parkinson EMA gate
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    # Long 60-day EMA provides a persistent regime indicator to reduce churn
    vol_proxy = EMA(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(10.0 * (ZSCORE(vol_proxy) - 0.5)))
    
    # 4. Composite Signal Construction
    # Blend momentum and gap alpha with higher weighting on the filtered gap signal
    raw_signal = (RANK(mom) * 0.5) + (gap_alpha * 0.5)
    
    # 5. Final smoothing: EMA(10) effectively dampens turnover without losing signal lag
    # Apply regime gate to the combined signal for conditional exposure
    return RANK(EMA(raw_signal * regime_gate, 10))