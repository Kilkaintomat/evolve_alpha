from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Trend Momentum: Institutional conviction component
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 60)

    # 2. Overnight Gap Mean Reversion: Captures the overnight/intraday return premium
    gap = (open_p / close_prev) - 1.0
    gap_reversion = -1.0 * gap

    # 3. Volatility Dampener: Parkinson range for idiosyncratic risk
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    # Squared penalty to aggressively penalize high-volatility names that hinder Martin ratio
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 4. Microstructure: Close-to-VWAP divergence reversal
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Liquidity Gate: 60-day Amihud to match pool membership logic
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).median()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 6. Signal Synthesis: Combined alpha with tuned weights
    # Momentum (0.5), Gap Reversion (0.25), and Close-VWAP Reversion (0.25)
    raw_signal = (0.5 * ZSCORE(trend) + 0.25 * ZSCORE(gap_reversion) - 0.25 * ZSCORE(micro_reversion))
    raw_signal = raw_signal * vol_gate * liq_penalty

    # 7. Final Rank output for stability in beta-neutral execution
    return RANK(raw_signal)