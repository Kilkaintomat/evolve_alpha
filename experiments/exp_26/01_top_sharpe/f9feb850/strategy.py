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
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 2. Hybrid Trend Momentum: Combine 60-day and 120-day trends
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Liquidity-Weighted Overnight Gap: Priority on high-turnover names
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio * RANK(turnover)

    # 4. Decay-Weighted Volatility Dampener: Parkinson range indicator
    # Using decaying weights to prioritize recent volatility shifts
    parkinson = (np.log(high) - np.log(low)).pow(2)
    vol_gate = 1.0 / (1.0 + RANK(DECAYLINEAR(parkinson, 60)).pow(2))

    # 5. Microstructure Filter: Close-to-VWAP divergence to capture mean reversion
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine using macro-conditioned weights
    raw_signal = (0.5 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Final ranking with reduced EMA smoothing (3) to increase signal freshness
    return RANK(EMA(raw_signal, 3))