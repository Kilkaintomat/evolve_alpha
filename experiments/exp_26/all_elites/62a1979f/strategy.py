from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_SUM, DECAYLINEAR, TS_MEAN

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility captures range-based risk over a window for robust idiosyncratic scaling
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Volume-Weighted Returns: Capture institutional conviction
    # Using a 120-bar window for persistence
    vw_ret = DECAYLINEAR(ret * v, 120) / (DECAYLINEAR(v, 120) + 1e-9)
    
    # 2. Idiosyncratic risk scaling: Use 60-bar Parkinson Volatility
    # Dividing by idiosyncratic risk ensures the alpha isn't just capturing volatile junk
    p_vol = get_parkinson_vol(h, l, 60)
    scaled_alpha = vw_ret / (p_vol + 1e-9)
    
    # 3. Macro-Regime Filter: Capture FX-driven volatility regimes
    # Normalize USDRUB trend to modulate signal exposure during high-stress periods
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_filter = 1.0 - RANK(usd_trend.rolling(60).std())
    
    # 4. Liquidity/Volatility Gate: Dampened liquidity normalization
    # Using a 120-bar EMA to prevent noise in liquidity gate reactive-ness
    vol_mean = EMA(v, 120)
    vol_regime = v / (vol_mean + 1e-9)
    liq_gate = np.tanh(vol_regime)
    
    # 5. Final signal synthesis
    # Combine the risk-scaled alpha with a liquidity gate and macro filter
    final_signal = scaled_alpha * liq_gate * regime_filter
    
    # Cross-sectional ZSCORE to ensure consistent ranking output
    return ZSCORE(final_signal)