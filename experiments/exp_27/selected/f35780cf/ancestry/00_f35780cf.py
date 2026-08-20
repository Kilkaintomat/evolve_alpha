from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Gap-drift decomposition
    # Using rank-normalized components to preserve cross-sectional relative signals
    overnight_gap = (open_p / close.shift(1)) - 1
    intraday_drift = (close / open_p) - 1
    noise_decomp = RANK(overnight_gap) + RANK(intraday_drift)
    
    # 2. Liquidity-Beta Interaction
    # Capture co-movement between volume and market liquidity shocks
    # Using 20-bar rolling to match the desired shorter information horizon
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    val_shock = (val / val.rolling(20).mean()) - 1
    liq_interaction = CORR(resid_ret, val_shock, 20)
    
    # 3. Composite Alpha Mechanism
    # Additive structure with rank-based components to stabilize distribution
    raw_signal = noise_decomp + (RANK(liq_interaction) * 0.5)
    
    # 4. Temporal Smoothing: 15-bar EMA for responsive alpha capture
    # Optimized window to balance decay horizon and turnover regularizer penalty
    smoothed = EMA(raw_signal, 15)
    
    # 5. Final Cross-Sectional Ranking
    # Enforces stability for beta-neutral book projection
    return ZSCORE(RANK(smoothed))