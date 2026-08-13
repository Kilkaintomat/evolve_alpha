from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Amihud Illiquidity Proxy: captures price impact per unit of ruble turnover
    # A higher value indicates lower liquidity and potentially higher risk premia
    amihud = np.abs(ret) / (value + 1e-9)
    
    # 2. Smooth the illiquidity metric over 20 days to filter out idiosyncratic spikes
    # Rolling mean provides a stable baseline for liquidity-risk assessment
    smooth_amihud = TS_MEAN(amihud, 20)
    
    # 3. Incorporate price relative to 20-day mean to capture mean-reversion
    # This balances liquidity risk with short-term price exhaustion signals
    price_dev = (close / TS_MEAN(close, 20)) - 1.0
    
    # 4. Construct composite signal: liquidity-risk adjusted price momentum
    # We subtract normalized illiquidity from the trend to favor liquid, trending names
    # and filter out illiquid stocks that may be prone to excessive slippage costs
    raw_signal = price_dev - ZSCORE(smooth_amihud)
    
    # 5. Final RANK cross-sectional transformation for a clean, stable book
    # ZSCORE normalization is applied beforehand to maintain cross-sectional dispersion
    return RANK(ZSCORE(raw_signal))