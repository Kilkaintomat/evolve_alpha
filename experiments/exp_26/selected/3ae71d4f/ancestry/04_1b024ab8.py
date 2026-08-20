from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Fast Reversal: 1-day lag return to capture microstructure mean-reversion
    # Using ZSCORE per bar to standardize the reversal signal across the cross-section
    reversal = -ZSCORE(r.shift(1))

    # 2. Structural Trend: 60-day price-volume correlation
    # Measures conviction of trend via volume support
    trend = TS_CORR(r, v, 60)

    # 3. Idiosyncratic Risk Dampening: Parkinson Volatility
    # Used to weigh down signals in high-volatility, noisy regimes
    log_range = (np.log(high) - np.log(low)).pow(2)
    vol_dampener = 1.0 / (1.0 + TS_MEAN(log_range, 60).pow(0.5))

    # 4. Multi-frequency Signal Synthesis
    # Additive blend of reversal and trend, dampened by idiosyncratic risk
    alpha = (reversal + ZSCORE(trend)) * vol_dampener

    # 5. Decay to manage signal turnover
    # 30-day window provides a sweet spot between reactivity and turnover management
    smoothed_alpha = DECAYLINEAR(alpha, 30)

    # 6. Beta Neutralization: Cross-sectional residualization
    # Estimates market beta cross-sectionally and removes it to isolate idiosyncratic alpha
    beta_est = TS_CORR(smoothed_alpha, mkt, 60) * (smoothed_alpha.rolling(60).std() / (mkt.rolling(60).std() + 1e-9))
    neutral_alpha = smoothed_alpha - (beta_est.shift(1) * mkt)

    # Final cross-sectional rank for the book mechanism
    return RANK(neutral_alpha)