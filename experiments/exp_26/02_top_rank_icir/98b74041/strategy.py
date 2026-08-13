from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for stable institutional persistence
    vol_conviction = EMA(vol, 252) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Overnight Gap: Capturing sentiment shift during non-trading hours
    gap_signal = (open_p / close_prev - 1.0) - (close / open_p - 1.0)

    # 3. Microstructure: Amihud-lite liquidity impact (return vs turnover)
    # Captures price noise that isn't backed by turnover
    amihud = ret.abs() / (turnover + 1e-9)
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0) * RANK(amihud)

    # 4. Volatility Gate: Non-linear Parkinson dampener
    # Non-linear gating (exponent 0.75) reduces impact on moderate volatility names
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.75))

    # 5. Macro-Regime Conditioning: Use USD trends to dampen signal in unstable FX regimes
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 6. Signal Synthesis: Combined Z-scored components for neutrality
    # ZSCORE normalization forces cross-sectional distribution to remain valid for projection
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(gap_signal) + 0.3 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # 7. Output Final RANK for beta-neutral alignment
    return RANK(raw_signal)