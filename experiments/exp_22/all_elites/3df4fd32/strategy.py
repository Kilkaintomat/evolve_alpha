from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, CORR
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted prices and volume-based metrics
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    u = panel['usdrub'].unstack('secid') # USDRUB serves as a macro-context proxy
    
    # Calculate short-term VWAP/Close divergence (5-day window to reduce noise)
    # Normalizing by close price accounts for scale differences across securities
    divergence = (v - c) / c
    
    # Normalize the signal intensity by trailing volatility to handle regime changes
    # This prevents high-volatility periods from dominating the signal rank
    vol = TS_STD(c / SHIFT(c, 1), 20)
    norm_divergence = divergence / (vol + 1e-9)
    
    # Capture macro-regime interaction
    # We correlate the stock's return trend with the macro context trend
    macro_trend = u / SHIFT(u, 5)
    interaction = CORR(c / SHIFT(c, 5), macro_trend, 20)
    
    # Combine microstructure signal with macro interaction
    # Signal is designed to capture mean-reversion in liquidity shocks
    alpha = -1.0 * norm_divergence * interaction
    
    # Apply a gentle smoothing to ensure signal stability and reduce turnover regularizer impact
    return SMA_CN(alpha, 5, 1)