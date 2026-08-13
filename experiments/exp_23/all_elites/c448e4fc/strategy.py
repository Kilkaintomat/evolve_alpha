from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data fields to wide format for cross-sectional processing
    adj = panel['adj_close'].unstack('secid')
    vol = panel['turnover'].unstack('secid')  # Using turnover ratio (volume/shares) instead of raw volume
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-adaptive regime component: compute 20-day trend of USDRUB
    # This modulates the momentum signal based on recent currency environment
    macro_trend = TS_MEAN(DELTA(usdrub, 1), 20)
    
    # 2. Liquidity-adjusted momentum: momentum (20d) normalized by turnover
    # Interaction term: multiply by macro_trend to tilt signal in relevant regimes
    mom = (adj - adj.shift(20)) / (adj.shift(20) + 1e-9)
    liquidity_signal = (mom * macro_trend) / (vol + 1e-9)
    
    # 3. Incorporate turnover volatility to penalize erratic trading regimes
    # This non-linear interaction reduces signal noise and style cramming
    turnover_vol = (vol.rolling(20).std() + 1e-9)
    combined_signal = liquidity_signal / turnover_vol
    
    # 4. Apply 12-bar DECAYLINEAR to smooth the factor path
    # Window chosen to balance turnover costs vs information decay (shorter than parent)
    smoothed_signal = DECAYLINEAR(combined_signal, 12)
    
    # Return Z-scored result for cross-sectional robustness
    return ZSCORE(smoothed_signal)