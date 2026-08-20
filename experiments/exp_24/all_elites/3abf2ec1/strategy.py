from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, REGBETA, DECAYLINEAR, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Capture execution pressure: price vs vwap, normalized by turnover
    # Captures institutional crowding or liquidity exhaustion
    price_pressure = (c / (vwap + 1e-12) - 1.0) * turnover

    # Heavily smooth signal to prioritize low-churn and long-horizon stability
    # 90 days reduces turnover regularizer penalty significantly
    smoothed = SMA_CN(price_pressure, 90, 1)
    
    # Apply decay to prioritize recent data while keeping the signal steady
    decayed = DECAYLINEAR(smoothed, 60)

    # Normalize by trailing volatility to manage risk-adjusted tail performance
    vol = TS_STD(ret, 60)
    scaled_alpha = decayed / (vol + 1e-12)

    # Beta-neutralization to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = scaled_alpha - beta.shift(1) * mkt

    return residual_alpha