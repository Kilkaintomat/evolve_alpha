from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series; unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Intraday VWAP-Close pressure
    # Normalize pressure via ZSCORE to ensure invariance to price magnitude
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk (Open/Close shift)
    # Captures overnight news impact, orthogonal to intraday trends
    overnight_gap = (o / c.shift(1)) - 1.0

    # 3. Liquidity weighting: Volume turnover depth
    # Normalize volume by shares outstanding (via turnover) to identify conviction
    turnover = panel['turnover'].unstack('secid')
    conviction = RANK(turnover)

    # 4. Momentum trend: DecayLinear(40) for directional persistence
    # Shortened from 60 to 40 to increase signal responsiveness
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 40)

    # 5. Composite signal: Combine anomalies and weight by conviction
    # Integrated overnight gap and microstructure pressure with momentum
    raw_signal = (trend_signal + vwap_pressure + overnight_gap) * conviction

    # 6. Risk-management: Scale factor by inverse 252-day trailing volatility
    # Down-weights unstable regimes to improve drawdown consistency
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    final_factor = RANK(raw_signal) / (hist_vol + 1e-9)

    return RANK(final_factor)