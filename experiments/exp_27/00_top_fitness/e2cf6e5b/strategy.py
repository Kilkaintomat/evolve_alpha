from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Exogenous macro context

    # 1. Institutional Trend Proxy: Correlation of return and volume (60-bar window)
    # Captures broader institutional trend-following dynamics with reduced noise
    flow_long = CORR(ret, vol, 60)

    # 2. Macro-Regime Filter: Normalize intensity by USDRUB volatility trend
    # Suppression of trading during high-noise regimes reduces unnecessary churn
    macro_regime = (usdrub / usdrub.shift(20) - 1.0).abs()
    regime_damping = 1.0 / (1.0 + macro_regime.rolling(60).mean())

    # 3. Path Quality Metric: Volatility-adjusted trend strength
    # Replaces saturated TS_RANK(ret, 5) to identify persistent directional movement
    path_quality = (ret.rolling(20).mean() / (ret.rolling(20).std() + 1e-9))

    # 4. Composite signal construction
    # Multiplicative interaction ensures signal is liquidity-backed and regime-aligned
    raw_signal = (flow_long * path_quality) * regime_damping

    # 5. Temporal Smoothing: Apply aggressive EMA(span=60)
    # Forces longer holding periods, reducing turnover regularizer penalty significantly
    smoothed = EMA(raw_signal, span=60)

    # 6. Final cross-sectional ranking
    # ZSCORE/RANK ensures stationary distribution for beta-neutral projection
    return ZSCORE(RANK(smoothed))