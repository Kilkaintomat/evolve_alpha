from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic residual return isolation
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Directional VWAP pressure (C/VWAP - 1) instead of absolute divergence
    # This captures the direction of the institutional force during the session
    vwap_pressure = (c / (vw + 1e-8)) - 1.0

    # 3. Robust Liquidity Factor: Use median 60-day Amihud to reduce noise
    # Amihud is price impact per unit of volume; median filters out outliers
    amihud = (resid_ret.abs() / (val + 1e-10))
    liquidity_factor = amihud.rolling(60).median()
    
    # 4. Overnight Gap: Abnormal event detection using 20-day volatility
    gap = (o / c.shift(1)) - 1.0
    gap_abnormal = gap / (gap.rolling(20).std() + 1e-8)

    # 5. Composite signal with directional weightings
    raw_signal = (vwap_pressure * 0.5) + (gap_abnormal * 0.3) - (liquidity_factor.rank(axis=1) * 0.2)

    # 6. Macro-Regime Filter: FX trend using 20-bar window as a regime multiplier
    fx_trend = (fx - fx.shift(20)) / (fx.shift(20).abs() + 1e-8)
    regime_filter = np.tanh(fx_trend * 5)

    # 7. Smoothing: Increase EMA period to 40 to reduce signal turnover costs
    smoothed = EMA(raw_signal * regime_filter, 40)

    # 8. Final Output: RANK-based normalization for ordinal consistency
    return RANK(smoothed)