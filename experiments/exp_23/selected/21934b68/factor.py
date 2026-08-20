from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Liquidity Proxy: Corwin-Schultz Spread (simplified daily range)
    # Captures intrinsic bid-ask spread; higher spread indicates higher transaction costs
    hl_ratio = np.log((h / l))**2
    spread = hl_ratio.rolling(5).mean()
    
    # Intraday vs Overnight Decomposition
    # Intraday momentum often persists, while overnight gaps provide mean-reversion
    intraday = (c - o) / (o + 1e-9)
    overnight = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
    
    # Abbreviated Trend with Liquidity Penalty
    # Momentum adjusted by relative volume and penalized by spread
    trend = intraday + 0.5 * overnight
    v_rel = v / (TS_MEAN(v, 20) + 1e-9)
    raw_signal = trend * v_rel / (spread + 1e-6)
    
    # Robust smoothing using a 60-day window to minimize churn
    # DECAYLINEAR ensures the signal remains responsive while enforcing low turnover
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ranking to enforce market-neutrality and liquidity-capping survival
    # Returns the ranked signal, which is robust and persistent
    return RANK(smoothed)