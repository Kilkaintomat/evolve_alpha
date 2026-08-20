from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MAX, TS_MIN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Beta-neutralization: Focus on idiosyncratic returns
    # Estimate beta on a 252-day window to maintain consistent risk profile
    returns = adj_c.pct_change(1)
    beta = REGBETA(returns, mkt_ret, 252)
    residual_ret = returns - (beta.shift(1) * mkt_ret)
    
    # 2. Magnitude-aware momentum: Use signed power to capture return intensity
    # SIGNEDPOWER(x, 0.5) dampens extreme moves while preserving direction
    momentum = SIGNEDPOWER(residual_ret, 0.5)
    
    # 3. Vol-of-vol filter: Parkinson range dampens unstable price discovery
    parkinson = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9))
    vol_damp = 1.0 / (parkinson + 1e-9)
    
    # 4. Integrate Amihud-style illiquidity proxy for microstructure stability
    # Measures cost of liquidity; scale by cross-sectional relative turnover
    amihud = ret.abs() / (val + 1e-9)
    liq_norm = 1.0 / (amihud.rolling(60).median() + 1e-9)
    
    # 5. Decay-weighted smoothing. Increased window to 90 to lower signal churn.
    # This directly improves the turnover regularizer and net fitness.
    smoothed_signal = DECAYLINEAR(momentum * vol_damp * liq_norm, 90)
    
    # 6. Final liquidity-relative normalization
    vol_norm = vol / (vol.rolling(60).median() + 1e-9)
    final_signal = smoothed_signal * vol_norm
    
    # 7. Return cross-sectional rank for stable long-only book holding
    return RANK(final_signal)