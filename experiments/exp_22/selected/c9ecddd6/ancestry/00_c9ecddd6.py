from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data for cross-sectional processing
    # Unstacking primitives for vector alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz (shorter 20d window for faster friction capture)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 20))

    # 2. Volatility Dampener: Parkinson range (20d window)
    # Multiplicative to avoid instability; used for adaptive signal intensity
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Beta-neutralized momentum (60d window to reduce turnover)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 60) + 1e-9), 60))

    # 4. VWAP Pressure: Price-to-VWAP deviation as institutional impact proxy
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Gap Component: Overnight return signal with longer-term smoothing
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 60))

    # 6. Liquidity Shock: Relative volume/turnover to capture liquidity-based regime shifts
    liquidity_shock = RANK(turnover / TS_MEAN(turnover, 60).replace(0, 1e-9))

    # 7. Composite Signal Construction
    # Weights diversified to reduce reliance on crowded trend signals and manage turnover
    raw_signal = (
        0.25 * trend + 
        0.15 * gap_signal - 
        0.15 * cs_spread - 
        0.20 * vwap_pressure + 
        0.25 * liquidity_shock
    ) * vol_dampener

    # 8. Final ranking ensures cross-sectional stability and neutralizes extreme outliers
    return RANK(raw_signal)