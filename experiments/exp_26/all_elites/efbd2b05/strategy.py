from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_SUM, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Conditioning: Scaled by relative trends to identify regime shifts
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())

    # 2. Hybrid Trend Momentum: Dual-window decay to capture multi-scale price action
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend_fast = DECAYLINEAR(ret * vol_norm, 60)
    trend_slow = DECAYLINEAR(ret * vol_norm, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow
    # Replace binary TS_SUM with continuous trend-strength score to smooth transitions
    breadth_score = ZSCORE(TS_MEAN(ret, 20))
    trend_signal = trend * breadth_score

    # 3. Volume-Weighted Overnight Gap: Information diffusion signal
    overnight_gap = (open_p / close.shift(1)) - 1.0
    gap_signal = overnight_gap * vol_norm

    # 4. Volatility Dampener: Parkinson range normalized by 252d mean to ensure stationarity
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    parkinson_norm = parkinson / parkinson.rolling(252).mean()
    vol_gate = 1.0 / (1.0 + RANK(parkinson_norm).pow(2))

    # 5. Microstructure Filter: Close-to-VWAP divergence captures mean reversion
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine using macro-conditioned weights
    raw_signal = (0.5 * ZSCORE(trend_signal) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # 7. Final ranking with EMA(20) buffer to reduce signal churn/turnover costs significantly
    return RANK(EMA(raw_signal, 20))