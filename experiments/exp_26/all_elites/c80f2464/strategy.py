from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_SUM, RANK, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity data
    # Using adj_close for returns and turnover for liquidity
    c = panel['adj_close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    brent = panel['brent'].unstack('secid')  # Exogenous macro context
    
    # Calculate a 20-day liquidity-weighted return momentum
    # This captures the 'slow' information diffusion identified as beneficial
    returns = c.pct_change(1)
    momentum = (returns.rolling(20).mean()) * (v.rolling(20).mean())
    
    # Macro-conditioned tilt: scale momentum by correlation with Brent
    # This biases the factor towards energy-sensitive names when oil is volatile
    macro_tilt = CORR(c, brent, 60)
    
    # Combine into a composite signal and apply EMA smoothing
    # Smoothing reduces churn (turnover_reg) and improves signal persistence
    raw_factor = momentum * macro_tilt
    smoothed_factor = EMA(raw_factor, span=20)
    
    # Return cross-sectionally stable ranking to neutralize broad market effects
    # ZSCORE/RANK ensures the factor is usable by the beta-neutral book
    return ZSCORE(smoothed_factor)