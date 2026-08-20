from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz proxy (60-day) to capture friction
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Liquidity Pressure: VWAP vs Close divergence to detect price-volume exhaustion
    # This provides a more stable liquidity indicator than pure turnover
    vwap_pressure = (c / (vwap + 1e-9)) - 1.0

    # 3. Path Quality: Long-term trend consistency (60-day R-squared)
    trend_consistency = RSQUARE_T(c, 60)

    # 4. Overnight Alpha: Log gap return (Increased weighting for high-alpha capture)
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Raw Alpha Construction: Optimized component blend
    # Increased gap weight (0.6) and added VWAP pressure (0.4)
    raw_signal = (-0.2 * RANK(cs_spread)) + (0.6 * RANK(gap)) + (0.4 * RANK(vwap_pressure)) + (0.4 * RANK(trend_consistency))

    # 6. Final Smoothing: 120-day DECAYLINEAR to lower churn significantly
    # This addresses the high signal_turnover_ann penalty of the previous generation
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Return final cross-sectional rank for execution
    return RANK(smoothed_signal)