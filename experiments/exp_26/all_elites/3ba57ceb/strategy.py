from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Structural Trend Momentum: 180-day decay to focus on persistent institutional flows
    # Volume conviction helps filter out low-intensity noisy price action
    vol_conviction = EMA(vol, 180) / (TS_MEAN(vol, 180) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 180)

    # 2. Refined Microstructure: Close-to-VWAP divergence scaled by Amihud illiquidity
    # This captures short-term reversion anomalies while accounting for liquidity constraints
    amihud = ret.abs() / (turnover + 1e-9)
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0) * RANK(amihud)

    # 3. Directional Macro-Sensitivity: Rolling correlation with USDRUB returns
    # Captures regime-specific risk, allowing the factor to tilt away from assets sensitive to FX shocks
    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
    macro_gate = 1.0 - RANK(TS_CORR(ret, fx_ret, 60).abs())

    # 4. Adaptive Volatility Dampener: Parkinson range-based filter
    # Linear ranking replaces brittle exponents to better handle cross-sectional vol dispersion
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Signal Synthesis: Combined components with adjusted weights
    # Emphasizing trend persistence and adding directional macro conditioning to improve sortino
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # Output final rank to ensure cross-sectional stability and beta-neutral alignment
    return RANK(raw_signal)