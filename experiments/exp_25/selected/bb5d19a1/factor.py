from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Amihud Illiquidity Proxy: capture price impact per unit of ruble turnover
    # A higher value signals lower liquidity, useful for filtering high-slippage risk
    amihud = np.abs(ret) / (value + 1e-9)
    smooth_amihud = TS_MEAN(amihud, 20)
    
    # 2. Price Mean-Reversion Component: relative deviation from 20-day mean
    price_dev = (close / TS_MEAN(close, 20)) - 1.0
    
    # 3. Overnight Momentum: capturing the gap-close effect
    # Distinguishes overnight information flow from daily price momentum
    overnight = (open_p / SHIFT(close, 1)) - 1.0
    
    # 4. Construct composite signal with diversification into overnight/intraday
    # Use ZSCORE to normalize disparate scales before aggregation
    raw_signal = ZSCORE(price_dev) + (ZSCORE(overnight) * 0.5) - ZSCORE(smooth_amihud)
    
    # 5. Volatility adjustment: penalize high-volatility names to improve Martin ratio
    # Scaling by inverse volatility prevents noise from dominating the ranking
    vol_scale = 1.0 / (TS_STD(raw_signal, 20) + 1e-9)
    norm_signal = raw_signal * vol_scale
    
    # 6. Final RANK cross-sectional transformation for a clean, stable book
    # RANK ensures a monotonic, predictable structure for the selection engine
    return RANK(norm_signal)