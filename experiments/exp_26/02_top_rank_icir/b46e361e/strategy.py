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

    # 1. Trend Momentum: Extended to 252-day decay to maximize persistence and lower churn
    vol_conviction = EMA(vol, 252) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Decomposition: Overnight gap vs Intraday performance to capture sentiment
    # Isolates price action outside of active trading hours for alpha discovery
    gap_signal = ZSCORE((open_p / close_prev - 1.0) - (close / open_p - 1.0))

    # 3. Volatility and Liquidity Dampener
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 252) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))

    # 4. Macro-Regime Conditioning: Dampen during FX volatility
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 5. Microstructure Filter: Close-to-VWAP divergence proxy
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine trend, gap, and microstructure factors
    # ZSCORE ensures robust cross-sectional balancing before scaling by gates
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * gap_signal - 0.2 * ZSCORE(micro_reversion)) * vol_liq_gate * macro_gate

    # 7. Final Ranking for Beta-Neutral book execution
    # Ensures a neutral cross-sectional distribution for the orthogonal projection
    return RANK(raw_signal)