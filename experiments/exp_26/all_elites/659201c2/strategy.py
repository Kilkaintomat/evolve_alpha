from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close for returns to avoid split/dividend bias
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    close = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Dual-window momentum blend to capture different information diffusion speeds
    # 20-day captures short-term trend; 126-day captures medium-term persistence
    ret_20 = (adj_c / adj_c.shift(20)) - 1.0
    ret_126 = (adj_c / adj_c.shift(126)) - 1.0
    momentum = (ret_20 * 0.4) + (ret_126 * 0.6)
    
    # 2. Additive Microstructure Reversal Component
    # Close relative to VWAP identifies short-term mean reversion pressure
    # Conditioned by volume relative to 20-day mean to ensure liquidity
    vwap_diff = (close - vwap) / (vwap + 1e-9)
    vol_norm = val / (TS_MEAN(val, 20) + 1e-9)
    reversal_signal = -vwap_diff * vol_norm
    
    # 3. Combine momentum and microstructure effects
    # Additive structure avoids the instability of multiplicative regimes
    raw_signal = momentum + (reversal_signal * 0.3)
    
    # 4. Smooth with 25-day EMA to improve signal persistence and reduce turnover cost
    # EMA span increased to reduce churn as observed in high-turnover parent metrics
    smoothed = EMA(raw_signal, span=25)
    
    # 5. Cross-sectional normalization for uniform distribution
    return ZSCORE(smoothed)