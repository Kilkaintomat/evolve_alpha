from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for maximal persistence consistent with volatility
    vol_conviction = EMA(vol, 252) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Decomposition: Overnight gap vs Intraday performance
    gap_signal = ZSCORE((open_p / close_prev - 1.0) - (close / open_p - 1.0))

    # 3. Liquidity Logic: Exponentially modulated Amihud for non-linear risk filtering
    # Replaced linear RANK(amihud) with exponential to avoid over-filtering liquid names.
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(120).mean()
    liq_filter = np.exp(-10.0 * RANK(amihud))

    # 4. Volatility/Liquidity Gate: Parkinson noise suppression
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(120).mean().pow(0.5)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Microstructure Filter: Close-to-VWAP divergence with aligned 252-day window
    # Aligning the reversion window to the trend window reduces churn caused by signal dissonance.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    micro_reversion_long = micro_reversion.rolling(252).mean()

    # 6. Signal Synthesis
    # Weights prioritized to slow trend and moderate microstructure reversion.
    raw_signal = (0.5 * ZSCORE(trend) + 0.2 * gap_signal - 0.3 * ZSCORE(micro_reversion_long)) * vol_liq_gate * liq_filter

    # Return final rank for beta-neutral execution
    return RANK(raw_signal)