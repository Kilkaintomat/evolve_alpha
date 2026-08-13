from __future__ import annotations
import pandas as pd
from helper import EMA, TS_CORR, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for vectorized operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Momentum: 120-day return to target structural price diffusion
    # Longer windows improve stability and reduce sensitivity to microstructure noise
    momentum = (c / SHIFT(c, 120)) - 1
    
    # 2. Conviction: Price-Volume Correlation over 60 days
    # High correlation between price and volume indicates strong market conviction
    pv_conviction = TS_CORR(ret, v, 60)
    
    # 3. Liquidity/Volume Filter: Relative volume to normalize for asset size
    # Using 120-day EMA of volume as a baseline to identify abnormal interest
    rel_vol = v / (EMA(v, 120) + 1e-9)
    
    # 4. Composite signal generation
    # Multiplicative interaction balances momentum strength, conviction, and volume liquidity
    raw_signal = momentum * pv_conviction * rel_vol
    
    # 5. Long-window smoothing to minimize turnover
    # 120-day EMA aligns with the structural horizon of the momentum component
    smoothed = EMA(raw_signal, span=120)
    
    # 6. Final cross-sectional Z-score for robust ranking
    # Ensures consistent cross-sectional distribution for the beta-neutral book
    return ZSCORE(smoothed)