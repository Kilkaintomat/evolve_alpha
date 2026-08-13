from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Using ZSCORE to capture news-driven bias while controlling for cross-sectional noise
    overnight_gap = ZSCORE(np.log(o / (c.shift(1) + 1e-9)).clip(-0.1, 0.1))

    # 2. Structural Anomaly: Volume-weighted price pressure
    # Detects institutional flow pushing price relative to VWAP
    price_pressure = RANK((c - vwap) / (c + 1e-9) * np.log1p(vol / (vol.rolling(20).mean() + 1e-9)))

    # 3. Path Quality: Volatility-normalized trend
    # Uses Parkinson range to detect trend quality; 60-day window reduces noise compared to 30-day
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_strength = RANK(ret.rolling(60).mean() / (np.sqrt(parkinson) + 1e-9))

    # 4. Residualized Alpha component
    # Beta-neutralization using REGBETA to isolate idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_res = ret - (beta.shift(1) * mkt_ret)
    residual_alpha = RANK(alpha_res.rolling(20).mean())

    # 5. Signal Synthesis with multi-resolution smoothing
    # Increased decay windows to 252/504 to reduce turnover and increase rank autocorrelation
    raw_signal = (0.3 * overnight_gap + 0.3 * price_pressure + 0.2 * trend_strength + 0.2 * residual_alpha)
    smoothed_signal = 0.5 * EMA(raw_signal, 252) + 0.5 * EMA(raw_signal, 504)

    # 6. Adaptive Adjustment: Regime-aware scaling
    # Using market volatility to dampen signal noise during high-stress market phases
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    final_signal = smoothed_signal / (ret.rolling(60).std() + 1e-9) * np.tanh(EMA(mkt_ret, 60) / mkt_vol)

    # Return final cross-sectional rank for long-only book eligibility
    return RANK(final_signal)