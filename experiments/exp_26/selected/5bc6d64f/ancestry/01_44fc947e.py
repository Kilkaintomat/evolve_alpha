from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Momentum: 40-day volume-adjusted trend for stability
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Reversal: 5-day decay-weighted sum to capture short-term exhaustion
    reversal = -RANK(DECAYLINEAR(ret, 5))

    # 3. Microstructure: Value-Turnover Interplay
    # Correlation between return and value turnover identifies liquidity shocks
    val_turnover = val / (TS_MEAN(val, 60) + 1e-9)
    liq_interplay = TS_CORR(ret, val_turnover, 20)

    # 4. Volatility Filter: Parkinson-normalized structural filter
    # Robustness against extreme regimes improves Sortino and Martin ratios
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_filter = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))

    # 5. Signal Synthesis: Weighted combination
    # Using ZSCORE for robust cross-sectional balancing
    # Weights are calibrated to capture trend(0.4), reversal(0.4), and liquidity(0.2)
    raw_signal = (0.4 * ZSCORE(trend) + 0.4 * ZSCORE(reversal) + 0.2 * ZSCORE(liq_interplay)) * vol_filter

    # 6. Smoothing: 40-day EMA to reduce annual turnover and maintain signal persistence
    # Higher smoothing window reduces churn which improves net fitness after turnover penalty
    return RANK(EMA(raw_signal, 40))