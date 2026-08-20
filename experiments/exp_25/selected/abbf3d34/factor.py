from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market and macro data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure friction: use close-vwap divergence as a mean-reversion signal
    # This captures short-term liquidity imbalances that tend to mean-revert.
    price_pressure = (vwap - c) / c
    
    # 2. Dynamic beta estimation to differentiate cross-sectional sensitivity
    # Using a 250-day window to capture stable security-specific beta
    stock_beta = REGBETA(ret, mkt_ret, 250)
    
    # 3. Macro-context integration
    # Modulate pressure by beta to differentiate how different stocks react to market-wide themes
    # Use RANK to keep the signal distribution stable
    regime_modulated_signal = ZSCORE(price_pressure) * RANK(stock_beta)
    
    # 4. Smoothing: Increased EMA window to 60 to reduce signal churn
    # This addresses the high turnover regularizer penalty observed in the parent.
    smoothed_signal = EMA(regime_modulated_signal, 60)
    
    # 5. Final cross-sectional normalization
    # ZSCORE improves robustness for the long-only selection book
    return ZSCORE(smoothed_signal)