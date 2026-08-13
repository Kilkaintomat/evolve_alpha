from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP pressure
    # Captures execution imbalance; scaled by volume rank
    pressure = (c / vw - 1) * RANK(vol)
    
    # 2. Corwin-Schultz Spread Proxy
    # Uses high and low ratios to estimate microstructure friction/liquidity cost
    h_l = (hi / lo).clip(lower=1.0)
    spread = 2 * (h_l.rolling(2).max().pipe(np.sqrt) - h_l.pipe(np.sqrt)) / (3 - 2 * np.sqrt(2))
    
    # 3. Trend signal with range-based volatility normalization
    # Normalizing trend by daily range provides a more robust signal than raw price levels
    range_norm = (hi - lo) / (c + 1e-9)
    vol_adj = TS_MEAN(range_norm, 20)
    trend_signal = (c / c.shift(20) - 1) / (vol_adj + 1e-6)
    
    # 4. Macro-conditioning: FX correlation signal
    # Interaction term captures regime-dependent sensitivity to Ruble-USD volatility
    fx_corr = CORR(c.pct_change(), fx.pct_change(), 40)
    
    # 5. Hybrid Alpha Construction
    # Combine microstructure (pressure), liquidity (spread), and trend with macro bias
    raw_signal = (pressure * 0.4) - (spread * 0.2) + (trend_signal * 0.4)
    conditioned_signal = raw_signal * (1 + ZSCORE(fx_corr))
    
    # 6. Smoothing: EWMA instead of DECAYLINEAR for better reactivity
    # Alpha=0.1 provides a decay comparable to ~20 days, reducing churn penalty
    smoothed = conditioned_signal.ewm(alpha=0.1, adjust=False).mean()
    
    # 7. Final Ranking
    # Uniform rank distribution is optimal for long-short beta-neutral book construction
    return RANK(smoothed)