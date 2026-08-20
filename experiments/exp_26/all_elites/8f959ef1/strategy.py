from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Momentum: Institutional conviction through volume-weighted returns
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    # Extended window to 120 to improve signal persistence and lower turnover
    trend = EMA(ret * vol_conviction, 120)

    # 2. Overnight Gap Factor: Captures distinct overnight alpha behavior
    # Normalizing gap by close-to-close volatility or previous prices
    gap = (open_px - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_signal = EMA(gap, 20) * 0.5

    # 3. Volatility Dampener: Parkinson range to capture idiosyncratic risk
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 4. Microstructure Filter: Close-to-VWAP divergence scaled by liquidity
    # Scaling by volume percentiles ensures mean-reversion is only traded in liquid names
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * RANK(vol)

    # 5. Adaptive Macro Regime: Directional trend scaling
    # Instead of absolute volatility, we use the trend direction of USDRUB
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 + fx_trend # Direct scaling of alpha based on FX regime

    # 6. Signal Synthesis: Additive components with targeted decay
    # Balancing momentum, gap, and reversal components
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(gap_signal) - 0.2 * ZSCORE(micro_reversion)) * vol_gate * macro_mod

    # 7. Final Rank output for beta-neutral book stability
    return RANK(raw_signal)