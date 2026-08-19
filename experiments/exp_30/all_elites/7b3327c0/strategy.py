from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Using a standard 250-bar window for beta stability
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt
    
    # Momentum component: 5-bar EMA of residual returns
    # Faster window to reduce signal latency and information decay
    momentum = EMA(res_ret, 5)
    
    # Microstructure: Amihud-style illiquidity filter (abs_ret / value)
    # Normalizing by rank ensures cross-sectional stability
    amihud = RANK(ret.abs() / (val + 1e-6))
    
    # Macro-conditioning: USDRUB trend to capture regime sensitivity
    # Uses 60-bar trend mean to modulate signal sensitivity
    fx_trend = usdrub.pct_change(60).rolling(60).mean()
    
    # Combine mechanisms using dynamic cross-sectional ranks
    # We focus on idiosyncratic momentum modulated by liquidity and FX environment
    raw_alpha = RANK(momentum) * (1.0 - amihud) * fx_trend
    
    # Final cross-sectional normalization ensures stability and well-distributed output
    return ZSCORE(raw_alpha)