from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, SIGNEDPOWER, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and ensure alignment
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    tv = panel['turnover'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Vol-Normalization: scale by 20-day rolling vol
    # Normalizing by TS_STD reduces dependence on nominal price levels
    vol_norm = pressure / (TS_STD(ret, 20) + 1e-9)

    # 3. Macro-Conditioning: Brent trend interaction
    # Capture directional liquidity flows relative to commodity-driven macro regimes
    brent_trend = brent / brent.shift(20) - 1.0
    macro_signal = vol_norm * brent_trend

    # 4. Liquidity Gate
    # Use relative turnover rank to filter for high-conviction events without clumping
    liq_gate = RANK(tv.rolling(20).mean())
    
    # 5. Non-linear Tail Differentiation
    # SIGNEDPOWER helps prevent signal redundancy in the cross-section
    raw_signal = SIGNEDPOWER(macro_signal * liq_gate, 0.5)

    # 6. Temporal Smoothing
    # Reduced window to 40 to balance turnover costs with information age
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 7. Beta Neutralization
    # Subtract market exposure to focus on residual alpha
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_signal = smoothed - (beta.shift(1) * mkt_ret)

    # 8. Cross-sectional Ranking
    # RANK ensures stable distribution and better rank_ic performance
    return RANK(neutral_signal)