from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR to improve persistence and reduce signal noise
    # Extended window reduces churn (turnover_regularization insight)
    vol_conviction = EMA(vol, 120) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Volatility and Liquidity Dampener
    # Parkinson range combined with liquidity ratio to penalize high-vol and illiquid regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 120) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))

    # 3. Macro-Regime Conditioning (mechanism_expansion insight)
    # Dampen signals during high FX volatility to improve Martin recency (martin_recency_improvement insight)
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usd_trend.abs().rolling(60).std())

    # 4. Microstructure Filter: Close-to-VWAP divergence proxy
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine trend with Microstructure, Vol-gate, and Macro-gate
    # ZSCORE ensures robust cross-sectional balancing before scaling
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_liq_gate * macro_gate

    # 6. Final Ranking for Beta-Neutral book execution
    # Ensures a neutral cross-sectional distribution
    return RANK(raw_signal)