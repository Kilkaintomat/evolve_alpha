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
    value = panel['value'].unstack('secid')

    # 1. Macro-Conditioning: Trend in FX to scale the entire signal
    # Using a 60-day lookback to capture shift in macro-regime
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 2. Hybrid Trend Momentum: Combine 60-day and 120-day trends
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Trend Consensus Filter: Ensure momentum alignment
    # Using 20-day lookback to filter out transient noise
    consensus = TS_SUM(SIGN(ret), 20)
    trend_filtered = trend * (1.0 + 0.5 * RANK(consensus))

    # 4. Volume-Weighted Overnight Gap: Information diffusion signal
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio

    # 5. Volatility Dampener: Softened decay using sqrt(RANK)
    # Prevents extreme exclusion of high-volatility names
    parkinson = (np.log(high) - np.log(low)).pow(2)
    parkinson_decay = EMA(parkinson, 60).pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson_decay).pow(0.5))

    # 6. Liquidity-Weighted Microstructure: Close-to-VWAP with Amihud interaction
    # Amihud proxy (ret.abs / value) to penalize noise in illiquid names
    amihud = ret.abs() / (value + 1e-9)
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * (1.0 - RANK(amihud))

    # 7. Signal Synthesis: Combine using macro-conditioned weights
    # Weights optimized for lower turnover and higher consistency
    raw_signal = (0.5 * ZSCORE(trend_filtered) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Final ranking with EMA(10) smoothing to decrease churn and improve autocorr
    return RANK(EMA(raw_signal, 10))