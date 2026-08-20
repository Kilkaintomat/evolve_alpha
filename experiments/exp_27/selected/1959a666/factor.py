from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, SHIFT, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Alpha: Overnight gap relative to intraday range
    # Captured as (Open/PrevClose - 1) / (High-Low/Close)
    gap = (o / SHIFT(c, 1) - 1)
    range_ = (h - l) / c
    raw_signal = gap / (range_ + 1e-6)
    
    # 2. Macro Interaction: Currency-sensitive regime filter
    # Interacting with 60-bar FX-beta to tilt toward stable currency-exposure names
    fx_beta = CORR(adj, usdrub, 60)
    conditioned_signal = raw_signal * (1 + fx_beta)
    
    # 3. Lottery Constraint: Penalize high-volatility names
    # Use Parkinson Range Volatility (High-Low range) as a proxy for risk
    volatility = TS_STD(range_, 20)
    
    # Apply penalty: reverse-rank the volatility and blend with the conditioned signal
    # This ensures names with excessive volatility are ranked lower (lottery effect mitigation)
    final_signal = EMA(conditioned_signal - volatility, 21)
    
    # 4. Final cross-sectional normalization
    # ZSCORE ensures stable cross-sectional positioning for the long-short book
    return ZSCORE(final_signal)