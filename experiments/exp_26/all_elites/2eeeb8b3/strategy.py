from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Lead-Lag Mechanism: Leverage information diffusion with volume-weighted returns
    # Using 60d window to capture slower institutional flow dynamics
    vw_ret = (ret * v).rolling(60).sum() / (v.rolling(60).sum() + 1e-9)
    lead_lag = vw_ret.shift(1) * mkt
    
    # 2. Refined Microstructure: Non-linear Amihud scaling
    # Using median to dampen impact of transient liquidity shocks
    illiquidity = (ret.abs() / (panel['value'].unstack('secid') + 1e-9)).rolling(60).median()
    liq_factor = 1.0 / (1.0 + illiquidity.pow(0.5))
    
    # 3. Alpha Composition: Combine structural momentum with liquidity-gated flow
    raw_signal = lead_lag * liq_factor
    
    # 4. Persistence Tuning: Lengthen smoothing to 252 (one year) to reduce regularizer
    # DECAYLINEAR provides a more responsive decay than standard EMA
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # 5. Beta-neutralization: Standard regime-adaptive alpha isolation
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Risk-weighting: Parkinson-based volatility scaling
    # Dampen signals during high-idiosyncratic-volatility regimes
    parkinson = (LOG(h / l))**2
    vol_gate = 1.0 / (parkinson.rolling(20).mean().pow(0.5) + 1e-9)
    
    final_signal = neutral_signal * vol_gate.clip(0, 5)
    
    # Use RANK for cross-sectional stationarity required by b2 projection
    return RANK(final_signal)