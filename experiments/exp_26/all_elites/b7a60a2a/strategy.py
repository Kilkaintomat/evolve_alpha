from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_SUM, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Conditioning: Scaled by FX and Brent trends to adapt to regime-switching
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())

    # 2. Hybrid Trend Momentum: Dual-window decay with continuous trend-strength filter
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend_fast = DECAYLINEAR(ret * vol_norm, 60)
    trend_slow = DECAYLINEAR(ret * vol_norm, 120)
    # Combine trends to capture both fast and slow alpha drivers
    trend = 0.4 * trend_fast + 0.6 * trend_slow
    # Continuous trend-strength score replaces noisy binary breadth
    trend_strength = TS_MEAN(ret, 20)
    trend_signal = trend * trend_strength

    # 3. Volume-Weighted Overnight Gap: Information diffusion signal
    overnight_gap = (open_p / close.shift(1)) - 1.0
    gap_signal = overnight_gap * vol_norm

    # 4. Volatility Dampener: Parkinson range normalized for stable cross-sectional comparison
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    # Normalize by long-term mean to ensure stability across regimes
    norm_parkinson = parkinson / (parkinson.rolling(252).mean() + 1e-9)
    vol_gate = 1.0 / (1.0 + RANK(norm_parkinson).pow(2))

    # 5. Microstructure Filter: Close-to-VWAP divergence captures intraday liquidity
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine using macro-conditioned weights and volatility gate
    raw_signal = (0.5 * ZSCORE(trend_signal) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # 7. Final ranking with 20-day EMA to reduce annual turnover and churn costs
    return RANK(EMA(raw_signal, 20))