from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstacking to wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
    # Using ZSCORE to normalize the cross-sectional impact of divergence
    intraday_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap: Captures liquidity shifts from close to open
    # Using ZSCORE to ensure it aligns with other components
    gap = ZSCORE((o / (c_prev + 1e-9)) - 1.0)
    
    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
    # Scaled by volume stability to filter out erratic, low-liquidity signals
    vol_stability = 1.0 / (TS_STD(v, 20) / (TS_MEAN(v, 20) + 1e-9) + 1e-9)
    ret_vol_corr = TS_CORR(ret, v, 20)

    # 4. Integrated Signal Construction
    # Combined signals and apply a volume-stability filter to reduce noise
    raw_signal = (intraday_pressure + gap) * ret_vol_corr * vol_stability

    # 5. Persistence Enforcement: Reduced DECAYLINEAR window to 45 days
    # Balances responsiveness and turnover, moving away from 60-day extreme persistence
    smoothed_alpha = DECAYLINEAR(raw_signal, 45)

    # 6. Final cross-sectional ranking
    # RANK ensures ordinal stability and normalization of the final output
    return RANK(smoothed_alpha)