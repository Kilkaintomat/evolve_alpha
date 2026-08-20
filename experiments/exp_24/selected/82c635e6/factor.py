from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap (0.95-1.05 clip reduces extreme noise)
    gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.95, 1.05)))

    # 2. Corwin-Schultz spread proxy for liquidity stress
    # High/Low ratio volatility is a direct proxy for liquidity-driven price dispersion
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    liq_stress = log_range.rolling(20).mean()

    # 3. Trend Consistency using 60-day RSQUARE to isolate structural alpha
    trend = RANK(RSQUARE_T(c, 60))

    # 4. Regime Mask: Adaptive market volatility normalization
    # Using a 60-day STD for faster reaction than the previous 120-day EMA
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis with optimized decay windows
    # Reduced decay from 720 to 120/60 to improve signal responsiveness
    raw_signal = (0.4 * DECAYLINEAR(gap, 60) + 
                  0.3 * DECAYLINEAR(trend, 120) + 
                  0.3 * RANK(-liq_stress)) * regime_mask
    
    # 6. Final Ranking
    return RANK(raw_signal)