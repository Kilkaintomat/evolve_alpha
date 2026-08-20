from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, REGBETA, DECAYLINEAR, SIGNEDPOWER, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Faster Beta-neutralization (126-day window) to capture regime changes
    beta = REGBETA(ret, mkt_ret, 126)
    residual_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Corwin-Schultz spread proxy as a superior microstructure friction estimator
    # Uses range (High/Low) to isolate bid-ask spread components
    log_hl = np.log(high / (low + 1e-9))
    spread_proxy = (log_hl.rolling(20).mean() / 3.0) 
    liquidity_damp = 1.0 / (spread_proxy + 1e-9)
    
    # 3. Magnitude-aware momentum with volatility normalization
    # Dividing by 20-day volatility prevents high-vol periods from skewing ranks
    vol_norm = 1.0 / (ret.rolling(20).std() + 1e-9)
    momentum = SIGNEDPOWER(residual_ret, 0.5) * vol_norm
    
    # 4. Smoothing and turnover management: DECAYLINEAR window kept at 90 for stability
    smoothed_signal = DECAYLINEAR(momentum * liquidity_damp, 90)
    
    # 5. Vol-relative turnover scaling to ensure scale-invariance
    rel_vol = vol / (vol.rolling(60).median() + 1e-9)
    final_signal = smoothed_signal * rel_vol
    
    # 6. Rank to map to stable cross-sectional deciles for the long-only book
    return RANK(final_signal)