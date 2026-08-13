from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, TS_STD, RANK, ZSCORE, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price data for microstructure and momentum
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Corwin-Schultz proxy: identifies liquidity friction through daily price ranges
    # Range-based measures are less sensitive to noise than high-frequency spread estimates
    h_lo = (np.log(h / lo))**2
    h_lo_lag = (np.log(h.shift(1) / lo.shift(1)))**2
    spread = EMA(h_lo, 5) + EMA(h_lo_lag, 5)
    
    # Liquidity-adjusted returns: mitigate impact of institutional trading shocks
    ret = c.pct_change(fill_method=None)
    amihud = ret.abs() / (v + 1e-6) # Use a safe epsilon to prevent division by zero
    
    # Momentum component: 20-day exponential trend to capture persistence
    mom = EMA(ret, 20)
    
    # Interaction: Combine liquidity friction (spread) with quality of trend
    # Inverse spread relationship: high spread usually leads to reversal
    raw_signal = ZSCORE(mom / (EMA(amihud, 20) + 1e-9) / (spread + 1e-9))
    
    # Macro-conditioning: Scale by the strength of the FX trend as a regime filter
    # Use ZSCORE on FX returns to reflect intensity rather than just direction
    usd_ret = usdrub.pct_change(fill_method=None)
    usd_strength = ZSCORE(EMA(usd_ret, 20))
    macro_conditioned = raw_signal * usd_strength
    
    # Volatility dampening: Shrink signals in high-volatility environments to protect capital
    vol_damp = TS_STD(ret, 20)
    dampened_factor = macro_conditioned / (vol_damp + 1e-9)
    
    # Apply longer smoothing window (25) to reduce turnover regularizer impact
    # A 25-day decay strikes a balance between regime responsiveness and signal stability
    return DECAYLINEAR(dampened_factor, 25)