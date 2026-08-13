from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Volume-weighted Price-VWAP divergence (pressure)
    # Normalizing by log volume to reduce sensitivity to extreme turnover days
    pressure = ((c - vw) / (c + 1e-9)) * np.log(vol + 1.0)

    # 2. Overnight Alpha: Gap return (Open/PrevClose). Captures overnight sentiment
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day window)
    # Beta estimation window kept at 20 for faster regime adaptation
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 4. Amihud Liquidity Factor: Normalize by turnover to tilt towards lower-cost, liquid names
    # Helps reduce the execution cost penalty in the final fitness calculation
    amihud = RANK(ret.abs() / (val + 1e-6))
    liq_weight = 1.0 / (amihud + 0.1)

    # 5. Dynamic Volatility Regime: Ratio of 5-day to 60-day Parkinson range volatility
    # Dampens the signal when short-term volatility deviates significantly from the 60-day norm
    p_vol = (np.log(h / (lo + 1e-9))**2)
    vol_short = p_vol.rolling(5, min_periods=2).mean()
    vol_long = p_vol.rolling(60, min_periods=20).mean()
    vol_ratio = vol_short / (vol_long + 1e-6)

    # 6. Alpha Assembly: Weighted combination with regime conditioning
    # Incorporating liquidity weight to improve execution quality
    raw_signal = (0.5 * ZSCORE(res_ret) + 0.3 * ZSCORE(pressure) + 0.2 * ZSCORE(gap)) * liq_weight
    scaled_signal = raw_signal / (vol_ratio + 1.0)

    # 7. Smoothing: 10-day EMA to balance signal reactivity and turnover
    # Increased responsiveness compared to previous versions to catch fast microstructure anomalies
    smoothed = EMA(scaled_signal, 10)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)