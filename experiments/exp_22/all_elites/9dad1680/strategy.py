from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data for cross-sectional processing
    # Using unstack for efficient vectorized alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz (40d window for responsiveness)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(DECAYLINEAR(hl_ratio, 40))

    # 2. Volatility Dampener: Parkinson range (20d window)
    # Multiplicative to avoid instability of division by noisy denominators
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Beta-neutralized momentum (40d window)
    # Shorter window to track regime shifts faster
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 40) + 1e-9), 40))

    # 4. VWAP Pressure: Price-to-VWAP deviation as institutional impact proxy
    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Gap Component: Overnight return signal to capture idiosyncratic moves
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 40))

    # 6. Composite Signal Construction
    # Weights diversified to reduce reliance on crowded trend signals
    raw_signal = (0.3 * trend + 0.2 * gap_signal - 0.2 * cs_spread - 0.3 * vwap_pressure) * vol_dampener

    # 7. Final ranking ensures cross-sectional stability
    return RANK(raw_signal)