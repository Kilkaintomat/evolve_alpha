from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Residualization: Isolate idiosyncratic returns early to maintain market neutrality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Microstructure: Absolute VWAP divergence targeting institutional pressure
    # Using absolute value to capture significant deviations regardless of direction
    vwap_spread = ((vw - c) / (c + 1e-8)).abs()

    # 3. Liquidity: Volatility-adjusted liquidity measure to improve signal robustness
    spread = (h / l.replace(0, 1e-8)).rolling(5).mean()
    amihud = (resid_ret.abs() / (val + 1e-10))
    # Normalize by local volatility to ensure liquid regimes are prioritized
    liquidity_factor = spread / (TS_STD(amihud, 20) + 1e-8)

    # 4. Overnight Gap: Relative abnormal event detection
    gap = (o / c.shift(1)) - 1.0
    gap_abnormal = gap / (gap.rolling(20).std() + 1e-8)

    # 5. Composite signal combining microstructure, gap, and liquidity
    # Weightings derived from signal confidence
    raw_signal = vwap_spread * 0.4 + gap_abnormal * 0.3 + liquidity_factor * 0.3

    # 6. Macro-Regime Filter: FX trend using 20-bar window as a regime multiplier
    fx_trend = (fx - fx.shift(20)) / (fx.shift(20).abs() + 1e-8)
    regime_filter = np.tanh(fx_trend * 5)

    # 7. Smoothing: Tightened 10-bar EMA to improve responsiveness to alpha decay
    # Increased sensitivity targets the 5-bar decay horizon noted in the lineage
    smoothed = EMA(raw_signal * regime_filter, 10)

    # 8. Final Output: RANK-based normalization for ordinal consistency in cross-section
    return RANK(smoothed)