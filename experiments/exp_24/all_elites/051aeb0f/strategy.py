from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, CORR, RSQUARE_T, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures (begin x secid)
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Lead-Lag Alpha: Correlate stock returns with lagged market returns (60-day window)
    # Captures information diffusion delay which is persistent and structural
    lead_lag = CORR(ret, mkt.shift(1), 60)

    # 2. Trend Consistency: Dampen signals in mean-reverting regimes using RSQUARE_T(60)
    # Aligned with the lead-lag window (60) for consistency in persistence assumptions
    trend_consistency = RSQUARE_T(ret, 60).clip(0, 1)

    # 3. Hybrid Smoothing: Align EMA (60) and DECAYLINEAR (120) windows
    # This balances agility with memory while reducing high-frequency churn observed in previous iterations
    ema_smooth = EMA(lead_lag * trend_consistency, 60)
    smoothed_alpha = DECAYLINEAR(ema_smooth, 120)
    
    # 4. Beta-neutralization: Isolated idiosyncratic alpha
    # Estimating beta over 250 bars for stability; shifts focus purely to specific risk
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional ranking facilitates long-only book participation
    return RANK(residual_alpha)