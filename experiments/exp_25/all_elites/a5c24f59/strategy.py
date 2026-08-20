from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, EMA, LOG, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data to wide format; use adj_close for momentum and turnover for liquidity
    c = panel['adj_close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Compute idiosyncratic component via regression-residual mechanism
    # Regress returns on turnover to isolate liquidity-insensitive price trends
    # Use 20-day window to expand horizon and stabilize vs 3-day parent
    beta = REGBETA(ret, v, 20)
    res_ret = ret - beta.shift(1) * v
    
    # 2. Smooth the residual return signal to reduce high-frequency noise
    # EMA with 20-bar window provides target information horizon stability
    smoothed_res = EMA(res_ret, 20)
    
    # 3. Apply volume-weighted liquidity scaling (Amihud-style)
    # LOG transformation prevents single-bar outliers from dominating the cross-section
    # This forces the factor to prefer consistent liquidity trends over volume spikes
    liq_adj = LOG(v.rolling(20).mean() + 1e-6)
    
    # 4. Integrate signals and standardize cross-sectionally
    # Interaction between residual drift and liquidity stability improves alpha quality
    raw_alpha = ZSCORE(smoothed_res) * ZSCORE(liq_adj)
    
    # 5. Final ranking for the long-only book harness
    # Rank ensures cross-sectional consistency and aligns with book construction
    return RANK(raw_alpha)