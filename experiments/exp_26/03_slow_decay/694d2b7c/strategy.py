from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_SUM, DECAYLINEAR

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility captures range-based risk over a window for robust idiosyncratic scaling
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volume-Weighted Returns: Capture institutional conviction via liquidity-weighted drift
    # Using a 120-bar window provides higher signal persistence and lower turnover than short-term signals
    vw_ret = DECAYLINEAR(ret * v, 120) / (DECAYLINEAR(v, 120) + 1e-9)
    
    # 2. Idiosyncratic risk scaling: Use Parkinson Volatility to normalize returns
    # Dividing by idiosyncratic risk ensures the alpha isn't just capturing highly volatile junk
    p_vol = get_parkinson_vol(h, l, 60)
    scaled_alpha = vw_ret / (p_vol + 1e-9)
    
    # 3. Liquidity/Volatility Gate: Apply a tanh filter to ensure we hold names with consistent liquidity
    # Reducing turnover regularizer impact by enforcing stability in the cross-section
    vol_mean = v.rolling(60).mean()
    vol_regime = v / (vol_mean + 1e-9)
    liq_gate = np.tanh(vol_regime)
    
    # 4. Final signal synthesis
    # Combine the risk-scaled alpha with a liquidity gate to ensure valid rank-based output
    final_signal = scaled_alpha * liq_gate
    
    # Cross-sectional ZSCORE to ensure consistent ranking output for the beta-neutral book
    return ZSCORE(final_signal)