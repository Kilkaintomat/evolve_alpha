from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Long-term Flow Proxy: Institutional trend following
    # Captured as the correlation between return and volume to identify accumulation
    flow_long = CORR(ret, vol, 60)

    # 2. Path Quality Metric: Replace noisy exhaustion with trend strength
    # Measures volatility-adjusted return to identify persistent momentum
    trend_strength = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-9)

    # 3. Microstructure: VWAP divergence to capture price-value pressure
    vwap_pressure = (close / vwap) - 1

    # 4. Macro-Regime Filter: Suppress trading during FX volatility spikes
    # Reduces turnover during high-noise, high-churn market regimes
    fx_vol = usdrub.pct_change().rolling(20).std()
    fx_long = usdrub.pct_change().rolling(252).std()
    regime_filter = 1 - (fx_vol / (fx_long + 1e-9)).clip(0, 1)

    # 5. Composite signal construction
    # Multiplicative interaction aligns signals with structural liquidity
    raw_signal = (flow_long * RANK(vwap_pressure)) + RANK(trend_strength)
    filtered_signal = raw_signal * regime_filter

    # 6. Temporal Smoothing: Aggressively manage turnover
    # EMA(60) forces longer holding periods to reduce trading costs
    smoothed = EMA(filtered_signal, span=60)

    # 7. Final cross-sectional ranking
    # Standardize intensity for beta-neutral projection
    return ZSCORE(RANK(smoothed))