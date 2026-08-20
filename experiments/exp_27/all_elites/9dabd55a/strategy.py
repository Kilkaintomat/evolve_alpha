from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market features
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap: captures mean reversion of overnight drift
    gap = np.log(o / prev_c)
    
    # 2. Intraday Momentum: captures session-driven price pressure
    # Use 21-bar rolling average range to normalize intraday dispersion
    avg_range = TS_MEAN(h - l, 21)
    intraday = (c - o) / (avg_range + 1e-9)
    
    # 3. Macro Regime Filter: interaction with USDRUB trend to capture FX sensitivity
    # Break momentum style correlation by conditioning on currency regimes
    fx_trend = (usdrub / usdrub.shift(20) - 1)
    
    # 4. Liquidity scaling: use SIGNEDPOWER to prevent extreme volume outliers from skewing rank
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    vol_scaled = SIGNEDPOWER(vol_norm, 0.5)
    
    # 5. Integrate components into alpha signal
    # Combine momentum with macro tilt and liquidity scaling
    raw_alpha = (intraday - gap) * vol_scaled * fx_trend
    
    # 6. Apply extended DECAYLINEAR smoothing (60-bar) to improve stability and lower annual turnover
    # The previous 30-bar was too volatile, causing turnover issues
    smoothed = DECAYLINEAR(raw_alpha, 60)
    
    # 7. Final cross-sectional rank/zscore for beta-neutral robustness
    return ZSCORE(RANK(smoothed))