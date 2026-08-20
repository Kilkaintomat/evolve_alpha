from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for stable institutional persistence
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Decomposition: Overnight gap vs Intraday performance
    # Using ZSCORE of the gap spread to isolate sentiment shifts
    gap_signal = ZSCORE((open_p / close_prev - 1.0) - (close / open_p - 1.0))

    # 3. Microstructure: Amihud liquidity penalty (abs(ret) / value)
    # Captures price sensitivity to volume, prioritizing high-liquidity names
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 4. Macro-Regime Conditioning: Dampen during FX and Commodity volatility
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std() + brent_trend.abs().rolling(60).std())

    # 5. Microstructure Filter: Close-to-VWAP divergence proxy
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine trend, gap, and microstructure factors
    # Weights balanced for beta-neutral execution and lower turnover
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * gap_signal - 0.2 * ZSCORE(micro_reversion)) * liq_penalty * macro_gate

    # 7. Final Ranking
    return RANK(raw_signal)