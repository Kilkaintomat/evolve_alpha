from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, SHIFT, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, turnover, and macro data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Calculate directional count (up-days vs down-days) over a shorter 40-day window
    # Shorter window increases responsiveness while DECAYLINEAR handles smoothing
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    raw_signal = TS_MEAN(up, 40) - TS_MEAN(dn, 40)

    # Liquidity-weighting: weight the directional signal by current turnover rank
    # This ensures that high-volume trading regimes drive the alpha contribution
    liq_weight = RANK(turnover)
    signal = raw_signal * liq_weight

    # Apply volatility normalization: dampen signals during high-volatility periods
    # Using 20-bar rolling standard deviation of returns
    vol_damp = TS_STD(ret, 20) + 1e-6
    damped_signal = signal / vol_damp

    # Macro-regime conditioning: multiply by USDRUB trend to align with currency shifts
    # This forces the factor to correlate with prevailing macro-environment strength
    usd_trend = (usd - usd.shift(20)) / (usd.shift(20).abs() + 1e-6)
    final_signal = damped_signal * usd_trend

    # Apply DECAYLINEAR for final smoothing to manage turnover costs
    # Ensures signal persistence and reduces churn
    return DECAYLINEAR(final_signal, 20)