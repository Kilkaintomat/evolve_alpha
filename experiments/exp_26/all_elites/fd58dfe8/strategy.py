from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    # Exogenous context for macro-tilt
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. VWAP Divergence: Measures intraday pressure relative to VWAP
    # Captures flow conviction beyond simple price-only momentum
    intra_press = (close - vwap) / (vwap + 1e-9)

    # 2. Volume-Weighted Trend: 20d horizon to balance decay vs signal stability
    # EMA smoothing reduces noise in flow-conviction metrics
    vw_trend = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)

    # 3. Macro Regime Tilt: Capturing trends in Oil and FX
    # Normalizing macro trends to influence signal strength based on environment
    macro_trend = (EMA(usdrub.pct_change(5), 20) + EMA(brent.pct_change(5), 20))
    
    # 4. Name-specific Volatility Gate: Scaling signal by individual risk
    # Replaces global volatility with 20d name-specific return std
    stock_vol = ret.rolling(20).std()
    regime_gate = 1.0 / (1.0 + stock_vol.rolling(60).mean())

    # 5. Liquidity Penalty: Amihud-based measure to dampen noisy/illiquid names
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_factor = 1.0 / (1.0 + RANK(amihud))

    # 6. Alpha Synthesis: Combining intraday pressure, trend, and macro factors
    # Normalized components aggregated into a single cross-sectional signal
    raw_signal = (RANK(intra_press) + RANK(vw_trend) + RANK(macro_trend)) * liq_factor * regime_gate

    # 7. Final Normalization: Ensuring stable rank ordering for the beta-neutral book
    return ZSCORE(raw_signal)