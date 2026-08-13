from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide (begin x secid)
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = panel['close'].shift(1).unstack('secid')

    # 1. Microstructure: Execution Pressure (Price vs VWAP)
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Overnight Discovery: Gap anomaly
    gap = (open_p - prev_close) / (prev_close + 1e-9)

    # 3. Trend Exhaustion: Price divergence from 200-day mean
    # Helps filter signals occurring in extreme, non-reversible regimes
    sma200 = close.rolling(200).mean()
    trend_div = (close - sma200) / (sma200 + 1e-9)

    # 4. Integrate core signals with ZSCORE standardization
    # Liquidity shock acts as a penalty for erratic, high-noise volume
    liq_shock = ZSCORE(TS_RANK(value, 20))
    raw_alpha = ZSCORE(pressure) + ZSCORE(gap) - 0.5 * ZSCORE(trend_div) - liq_shock

    # 5. Stability Layer: Smoothing via EMA
    # 40-day window chosen to balance responsiveness with turnover reduction
    smoothed_alpha = EMA(raw_alpha, 40)

    # 6. Beta-Neutralization (Applied to smoothed signal for purity)
    # Strips out systemic market noise from the final alpha ranking
    beta = REGBETA(smoothed_alpha, mkt, 60)
    neutral_alpha = smoothed_alpha - beta * mkt

    # Final ranking for long-only book eligibility
    return RANK(neutral_alpha)