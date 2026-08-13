from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary data components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Structural Trend: IMAX(h, 30) measures price persistence.
    # Using 30 days provides responsiveness without excessive noise.
    trend_signal = IMAX(h, 30) / 30.0

    # 2. Microstructure Signal: VWAP/Close ratio measures price pressure.
    # Measures execution friction relative to the daily average.
    pressure = (vwap / c.replace(0.0, np.nan)) - 1.0

    # 3. Alpha Component: Market-residualized returns for cleaner idiosyncratic signal.
    # Estimate beta over 252 days to ensure robust market neutrality.
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 4. Volatility Scaling: Dampen high-volatility noise.
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaler = 1.0 / (vol + 1e-9)
    
    # 5. Composite signal synthesis.
    # Combine trend, microstructure pressure, and momentum residual.
    raw_signal = (RANK(trend_signal) - RANK(pressure) + RANK(res_ret)) * vol_scaler

    # 6. Smoothing: Apply EMA with 20-bar window to reduce churn and turnover costs.
    # This stabilizes the ranking and improves rank_ic persistence.
    return EMA(raw_signal, 20)