from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_STD, ZSCORE, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data structures
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # Calculate microstructure friction: normalized distance from VWAP
    # This captures short-term price pressure relative to execution benchmarks
    vwap_dist = (c - v) / (v + 1e-9)
    
    # Calculate macro-trend component: 20-day change in USD/RUB
    # This provides a regime-based multiplier to the microstructure alpha
    usd_delta = usd - SHIFT(usd, 20)
    macro_signal = vwap_dist * usd_delta
    
    # Calculate momentum component: 20-day price change
    # This maintains a core link to persistent price trends
    momentum = c - SHIFT(c, 20)
    
    # Combine signals and apply smoothing to reduce churn
    # DECAYLINEAR is used to stabilize rankings over a 20-day horizon
    combined_raw = DECAYLINEAR(RANK(macro_signal) + RANK(momentum), 20)
    
    # Scale by trailing volatility to ensure structural risk management
    # TS_STD(60, ...) provides a robust denominator for normalization
    vol_scale = TS_STD(combined_raw, 60) + 1e-9
    factor_final = combined_raw / vol_scale
    
    # Return cross-sectional ZSCORE to maintain stable rank distribution
    return ZSCORE(factor_final)