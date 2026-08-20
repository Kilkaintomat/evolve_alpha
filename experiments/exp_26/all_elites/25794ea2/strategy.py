from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Macro-Conditioning: Trend in FX to scale the entire signal
    # Using a 60-day lookback to capture shift in macro-regime
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 2. Hybrid Trend Momentum: Combine 60-day and 120-day trends
    # Balancing stability and recency to improve ICIR recency metrics
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Volume-Weighted Overnight Gap: Information diffusion signal
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio

    # 4. Volatility Dampener: Replace static rolling mean with decay-weighted Parkinson
    # Better captures recent volatility regimes to improve MDD
    parkinson = (np.log(high) - np.log(low)).pow(2)
    vol_gate = 1.0 / (1.0 + RANK(DECAYLINEAR(parkinson, 60)).pow(2))

    # 5. Microstructure Filter: Mean reversion weighted by Amihud liquidity
    # Amihud (ret.abs/turnover) captures cost of liquidity; weight reversion by it
    amihud = ret.abs() / (turnover + 1e-9)
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * RANK(amihud)

    # 6. Signal Synthesis: Combine using macro-conditioned weights
    # Shortened EMA smoothing window from 5 to 3 to increase signal freshness and reduce autocorrelation
    raw_signal = (0.5 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Final ranking with tighter EMA smoothing to reduce churn
    return RANK(EMA(raw_signal, 3))