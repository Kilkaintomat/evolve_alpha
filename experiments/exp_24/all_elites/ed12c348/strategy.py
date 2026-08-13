from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_STD, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Captured as logarithmic distance to minimize impact of outliers
    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # 60-day window for structural consistency and reduced noise in volatility estimation
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Macro Regime Filter: Linearized USDRUB trend conditioning
    # Linear scaling instead of tanh avoids saturation and signal inversion
    fx_trend = (EMA(usdrub, 60) - EMA(usdrub, 20)) / (EMA(usdrub, 60) + 1e-9)
    regime_mask = fx_trend * 10.0

    # 4. Mechanism Expansion: Cross-sectional lead-lag for residual alpha
    # Captures microstructure friction and lead-lag market effects
    beta = REGBETA(ret, mkt_ret, 60)
    lead_lag = ret - (beta.shift(1) * mkt_ret.shift(1))

    # 5. Signal Synthesis: Weighted combination
    # Blending structural trend, overnight gap, and lead-lag residual
    raw_signal = (0.35 * trend_consistency + 0.35 * overnight_gap + 0.3 * RANK(lead_lag))

    # 6. Recursive Smoothing: DECAYLINEAR with shorter windows to improve decay horizon
    # Targets lower turnover while maintaining info-efficiency (decay_horizon > 1)
    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 120) + 0.5 * DECAYLINEAR(raw_signal, 240)) * regime_mask

    # 7. Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_signal)