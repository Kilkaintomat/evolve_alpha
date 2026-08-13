from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, EMA, ZSCORE, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure Conviction: Price-Volume Correlation (60 days)
    # Captures alignment between price performance and trading activity
    pv_corr = TS_CORR(ret, volume, 60)
    
    # 2. Liquidity Surprise Component: VWAP-to-Close deviation
    # Identifies speculative excess; high divergence suggests institutional execution slippage
    liq_surprise = (c - vwap) / (c + 1e-9)
    
    # 3. Liquidity-Beta Interaction: Sensitivity to systemic market volume shocks
    vol_growth = (volume / volume.shift(1) - 1.0)
    mkt_vol_shock = vol_growth.mean(axis=1)
    liq_beta = REGBETA(vol_growth, mkt_vol_shock, 40)
    
    # 4. Composite Signal Construction: Non-linear interaction
    # Combine pv_corr and liq_surprise with a dampening of liq_beta
    # The interaction captures regimes where liquidity-driven drift is confirmed by volume
    raw_signal = ZSCORE(pv_corr * liq_surprise) - ZSCORE(liq_beta)
    
    # 5. Smoothing and Normalization: EMA(12) for higher responsiveness
    # Reduced span from 20 to 12 to target faster, more transient alpha signals
    smoothed_signal = EMA(raw_signal, 12)
    
    # Output cross-sectional rank for stable portfolio construction
    return RANK(smoothed_signal)