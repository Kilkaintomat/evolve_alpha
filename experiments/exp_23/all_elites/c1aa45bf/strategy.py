from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA, TS_MEAN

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

    # 1. Microstructure: VWAP divergence (institutional pressure proxy)
    vwap_spread = (vw - c) / (c + 1e-8)

    # 2. Liquidity: Combined Corwin-Schultz spread and Amihud measure
    # Amihud helps filter for high-impact flow, capturing potential liquidity-driven mispricing
    spread = (h / l.replace(0, 1e-8)).rolling(5).mean()
    amihud = (ret.abs() / (val + 1e-10))
    liquidity_factor = spread / (TS_MEAN(amihud, 20) + 1e-8)

    # 3. Overnight Gap: Captures mean-reversion following news flow
    gap = (o / c.shift(1)) - 1.0

    # 4. Composite signal combining microstructure, gap, and liquidity
    # Using a mix of price pressure and volume-based liquidity to identify mispricing
    raw_signal = vwap_spread * 0.4 + gap * 0.3 + liquidity_factor * 0.3

    # 5. Macro-Regime Filter: FX trend using 20-bar window for regime-alignment
    fx_trend = (fx - fx.shift(20)) / (fx.shift(20).abs() + 1e-8)
    regime_filter = np.tanh(fx_trend * 5)

    # 6. Residualization: Isolate idiosyncratic returns using 60-day beta
    # 60-day window provides a balance between stability and responsiveness to beta changes
    beta = REGBETA(ret, mkt, 60)
    resid_signal = (raw_signal * regime_filter) - (beta.shift(1) * mkt)

    # 7. Smoothing: Optimized 20-bar EMA to reduce turnover while maintaining alpha freshness
    smoothed = EMA(resid_signal, 20)

    # 8. Final Output: RANK-based normalization for ordinal consistency in cross-section
    return RANK(smoothed)