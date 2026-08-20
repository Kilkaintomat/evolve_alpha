from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, TS_CORR, EMA
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary signals using adjusted close for return-based metrics
    adj = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Capture 60-bar price momentum (trend strength)
    momentum = SLOPE_T(adj, 60)
    
    # Capture 60-bar liquidity depth (adv60)
    adv60 = TS_MEAN(val, 60)
    
    # Macro-conditioning: correlation between stock price and FX rate trend
    # Helps capture regime-specific beta to currency shocks
    fx_beta = TS_CORR(adj, usdrub, 60)
    
    # Combine momentum and liquidity into a refined signal
    # Use EMA to dampen noise and reduce signal turnover (churn)
    raw_signal = EMA(RANK(momentum) + RANK(adv60), 20)
    
    # Interaction: scale by macro-beta to tilt towards currency-sensitive names
    # We add 1 to ensure sign preservation before scaling
    conditioned_signal = raw_signal * (1 + fx_beta)
    
    # Normalize across the cross-section to maintain stable risk exposures
    # ZSCORE ensures the factor is well-behaved for long-short construction
    return ZSCORE(conditioned_signal)