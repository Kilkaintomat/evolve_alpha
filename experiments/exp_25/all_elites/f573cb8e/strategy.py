from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Price-Volume interplay: Correlation of returns and volume
    # Institutional flow pressure is persistent; 126-day window targets structural alpha
    # CORR captures the sign and intensity of order flow impact
    pv_corr = CORR(ret, vol, 126)
    
    # 2. Structural trend component
    # Relative proximity to 126-day max captures medium-term momentum/reversion
    # Added to the PV correlation to provide a multi-factor structural base
    price_trend = c / c.rolling(126).max() - 1.0
    
    # 3. Integrated Alpha
    # Combine stable structural price-volume flow with trend proximity
    raw_alpha = pv_corr + price_trend
    
    # 4. Persistence Optimization
    # Enforce long-term rank stability with a 252-bar DECAYLINEAR window
    # This drastically reduces signal churn (signal_turnover_ann) and improves Martin Ratio
    smoothed_alpha = DECAYLINEAR(raw_alpha, 252)
    
    # 5. Final output: RANK ensures cross-sectional robustness
    # NaN-safe ranking produces the cross-sectional order required by the harness
    return RANK(smoothed_alpha)