from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_SUM, SIGN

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
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Conditioning: Combined FX and Brent trend gate for regime robustness
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())

    # 2. Hybrid Trend Momentum: Dual-window decay to balance agility and stability
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = 0.4 * DECAYLINEAR(ret * vol_conviction, 60) + 0.6 * DECAYLINEAR(ret * vol_conviction, 120)
    
    # 3. Market Breadth Filter: Ensures momentum aligns with overall market sign consistency
    breadth_filter = TS_SUM(SIGN(ret), 20).pipe(RANK)
    
    # 4. Volatility Dampener: Decay-weighted Parkinson range to capture recent risk shifts
    log_range = np.log(high / (low + 1e-9))
    parkinson = EMA(log_range**2, 40).pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 5. Microstructure Filter: Close-to-VWAP divergence capturing mean reversion
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combined components with breadth-filtered trend
    raw_signal = (0.5 * ZSCORE(trend * breadth_filter) - 0.2 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # Final ranking with EMA smoothing to reduce churn and execution costs
    return RANK(EMA(raw_signal, 3))