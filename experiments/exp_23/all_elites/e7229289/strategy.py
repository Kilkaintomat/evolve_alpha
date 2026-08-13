from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and market data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic residual return isolation using 60-day window
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Directional VWAP pressure with non-linear scaling to emphasize conviction
    # SIGNEDPOWER(x, 1.5) provides a non-linear boost to extreme institutional drift
    vwap_pressure = SIGNEDPOWER((c / (vw + 1e-8)) - 1.0, 1.5)

    # 3. Robust Liquidity Factor: Use median 60-day Amihud to reduce noise
    amihud = (resid_ret.abs() / (val + 1e-10))
    liquidity_factor = amihud.rolling(60).median()
    
    # 4. Overnight Gap: Abnormal event detection using 20-day volatility
    gap = (o / c.shift(1)) - 1.0
    gap_abnormal = gap / (gap.rolling(20).std() + 1e-8)

    # 5. Composite signal with balanced directional weightings
    raw_signal = (vwap_pressure * 0.5) + (gap_abnormal * 0.3) - (liquidity_factor.rank(axis=1) * 0.2)

    # 6. Macro-Regime Filter: FX trend using 20-bar window as a regime multiplier
    # Captures broad sensitivity to domestic currency volatility
    fx_trend = (fx - fx.shift(20)) / (fx.shift(20).abs() + 1e-8)
    regime_filter = np.tanh(fx_trend * 5)

    # 7. Smoothing: Use DECAYLINEAR(20) to increase responsiveness vs previous EMA(40)
    # This reduces signal lag and helps capture short-term alpha decaying faster
    smoothed = DECAYLINEAR(raw_signal * regime_filter, 20)

    # 8. Final Output: RANK-based normalization for ordinal consistency
    return RANK(smoothed)