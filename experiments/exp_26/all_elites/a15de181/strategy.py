from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Faster Trend Momentum: 60-day decay to capture medium-term regime persistence
    vol_adj_ret = ret / (TS_STD(ret, 40) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 40) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 60)

    # 2. Intraday Pressure: Microstructure drift relative to VWAP
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - intraday_drift

    # 3. Robust Microstructure Gate: Using Parkinson range to dampen high-volatility regimes
    # Parkinson range provides a more stable estimate of volatility than TS_STD
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + RANK(parkinson).pow(0.5))

    # 4. Non-linear Liquidity Gate: RANK-based scaling to better distinguish liquidity tiers
    # SIGNEDPOWER helps prevent signal saturation and keeps liquidity-constrained assets from dominating
    liq_factor = RANK(turnover)
    liquidity_gate = 1.0 / (1.0 + liq_factor)

    # 5. Signal Synthesis: Combined components with volatility-dampening
    # Focus on balanced weighting to maintain signal stability across asset classes
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(intraday_pressure)) * vol_dampener * liquidity_gate

    # 6. Smoothing: 20-day EMA to reduce annual turnover and sharpen persistence
    # EMA window increased from 12 to 20 to address high signal_turnover_ann (41.7)
    return RANK(EMA(raw_signal, 20))