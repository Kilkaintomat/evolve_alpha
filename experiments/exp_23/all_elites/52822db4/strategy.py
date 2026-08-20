from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, TS_MEAN, SIGN, DELTA, TS_MAX, TS_MIN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Price vs VWAP deviation
    # Captures liquidity exhaustion relative to the daily average price
    pressure = (c / vwap) - 1.0

    # 2. Volatility Damping: Cross-sectional ZSCORE of Parkinson Range
    # Replaces static dampener with cross-sectional relative measure to isolate idiosyncratic volatility
    parkinson = (TS_MAX(h, 20) / (TS_MIN(l, 20) + 1e-9))
    vol_damp = -ZSCORE(parkinson)

    # 3. Conviction: Abnormal volume relative to 30-day mean
    # Using ZSCORE of volume ratio to identify high-conviction participation
    adv30 = TS_MEAN(vol, 30)
    conviction = ZSCORE(vol / (adv30 + 1e-9))

    # 4. Smoothing: DECAYLINEAR(60) window to stabilize signal and reduce turnover
    # Increased window to 60 to address churn and improve signal persistence
    smoothed_alpha = DECAYLINEAR(pressure * conviction * vol_damp, 60)

    # 5. Volatility Regime Filter: Continuous ZSCORE transition instead of binary SIGN
    # Captures the relative intensity of market volatility changes to avoid instability
    mkt_vol = TS_MEAN(mkt_ret.abs(), 20)
    regime_tilt = ZSCORE(mkt_vol - TS_MEAN(mkt_vol, 252))

    # 6. Final signal normalization
    # ZSCORE ensures the signal is robust across the liquid universe
    raw_signal = smoothed_alpha * regime_tilt
    return ZSCORE(raw_signal)