from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['high'].unstack('secid')
    tv = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by 20-day Parkinson range
    # Use a smoother volatility measure to reduce signal noise compared to daily h-l
    range_val = TS_MEAN((h - l) / (c + 1e-9), 20)
    vol_norm_pressure = pressure / (range_val + 1e-9)

    # 3. Liquidity Exhaustion Mechanism: abnormal volume vs 20-day mean
    # Identifies volume surges indicative of liquidity shocks rather than simple rank
    abnormal_vol = tv / (TS_MEAN(tv, 20) + 1e-9)
    raw_signal = vol_norm_pressure * abnormal_vol

    # 4. Market Trend Conditioning
    # Align signal with the prevailing 20-day market trend to improve RankICIR
    mkt_trend = np.sign(TS_MEAN(mkt_ret, 20))
    conditioned_signal = raw_signal * mkt_trend

    # 5. Temporal Smoothing: Increased window to 60 to reduce turnover/costs
    # Stabilizes the signal to match the 126-bar block fitness evaluation
    smoothed = DECAYLINEAR(conditioned_signal, 60)

    # 6. Final Cross-Sectional ZSCORE
    # Keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)