from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close pressure interaction
    # Captured as a non-linear rank to focus on institutional divergence
    vwap_pressure = RANK((vwap - c) / (c + 1e-9))

    # 2. Amihud liquidity proxy with market-wide scaling
    # Normalizing by market-wide median helps adjust for relative friction
    illiquidity = (np.abs(ret) / (v * c + 1e-6))
    amihud = RANK(illiquidity)

    # 3. Overnight component: Gap risk filtered by momentum
    # Using 5-day trend to align overnight noise with prevailing trend
    trend_5d = (c / c.shift(5)) - 1.0
    overnight_gap = RANK(((o / c.shift(1)) - 1.0) * np.sign(trend_5d))

    # 4. Momentum trend: Longer decay window (120) to reduce turnover
    # Captures persistence while minimizing high-frequency signal churn
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 120)

    # 5. Non-linear interaction: Combine signals multiplicatively to isolate alpha
    # Multiplicative interaction reduces reliance on purely additive components
    raw_signal = (trend_signal + overnight_gap) * (1.0 + vwap_pressure) * (1.0 + amihud)

    # 6. Risk-management: Volatility scaling (252-day)
    # Normalizing by volatility to improve the Sharpe-ratio contribution
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final signal: ZSCORE + EMA smoothing to improve rank autocorrelation
    # Smoothing with 10-day EMA helps reduce churn in the long-only book
    final_factor = ZSCORE(vol_adjusted)
    return EMA(final_factor, 10)