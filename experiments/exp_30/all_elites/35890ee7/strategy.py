from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Residual Return: Remove market beta exposure (trailing 250 bars)
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure Alpha: VWAP deviation captures short-term price-liquidity mismatch
    # Use relative volume as a weight to ensure we only target significant divergence
    vol_norm = v / v.rolling(60).median()
    vwap_pressure = (c - vw) / (c + 1e-9)
    alpha = -1.0 * vwap_pressure * vol_norm

    # 3. Incorporate Overnight Gap Reversion
    # Mean reversion on overnight gaps is a well-documented microstructure phenomenon
    gap = (o - prev_c) / prev_c
    alpha -= 0.5 * gap

    # 4. Volatility Scaling: Parkinson range normalization to reduce noise
    # 250-bar lookback for stability, aligning with beta estimation window
    parkinson = (h / (l + 1e-9)).rolling(250).mean()
    scaled_alpha = alpha / (parkinson + 1e-6)

    # 5. Smoothing and Ranking
    # Increased decay window (120) to enforce persistence and lower turnover costs
    # ZSCORE forces consistent cross-sectional ranking
    smoothed = DECAYLINEAR(scaled_alpha, 120)
    return ZSCORE(smoothed + resi_ret)