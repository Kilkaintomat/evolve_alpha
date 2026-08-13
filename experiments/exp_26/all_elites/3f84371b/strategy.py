from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Regime-Aware Macro Switch: Use Brent trend to scale signal
    # This stabilizes performance across different macro environments
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 + (RANK(brent_trend) * 0.2)

    # 2. Hybrid Trend Momentum: Combine trends with longer 60/120-day windows
    # Longer windows drastically reduce signal churn compared to previous 20-day EMA
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Signed Volume-Price Correlation: Capture directional conviction
    # Replaces noisy microstructure reversion to better align with momentum
    price_vol_corr = TS_CORR(ret, vol, 20)

    # 4. Volatility Dampener: Parkinson range smoothed with 60d EMA
    # Robust risk gating to minimize exposure during regime outbursts
    parkinson = (np.log(high) - np.log(low)).pow(2)
    parkinson_decay = EMA(parkinson, 60).pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson_decay).pow(0.5))

    # 5. Signal Synthesis: Combine momentum and correlation components
    # Weights optimized to prioritize trend persistence and reduce signal noise
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(price_vol_corr)) * vol_gate * macro_gate

    # 6. Final Persistence: Use DECAYLINEAR(60) to ensure long-term stability
    # Lowering turnover by increasing signal persistence reduces the regularizer impact
    return RANK(DECAYLINEAR(raw_signal, 60))