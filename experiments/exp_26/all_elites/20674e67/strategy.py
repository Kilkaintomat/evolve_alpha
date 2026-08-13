from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Amihud-Liquidity Filter: Target microstructure frictions, not just momentum.
    # Filters out noise spikes and captures liquidity risk premiums.
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    liq_gate = 1.0 / (1.0 + RANK(amihud))

    # 2. Volume-Weighted Momentum: 252-day decay for stable institutional persistence.
    # Scales returns by volume conviction to isolate higher-conviction trends.
    vol_conv = vol / (EMA(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 252)

    # 3. Microstructure Filter: Close-to-VWAP divergence to capture mean reversion.
    # Modulated by liquidity to prioritize high-conviction reversions.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Volatility Gate: Parkinson range dampener to penalize idiosyncratic noise.
    # Using a 60-day window to maintain local stability.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Signal Synthesis: Combine trend, reversion, and liquidity sensitivity.
    # Weights are balanced to prioritize long-term trend while keeping the short leg efficient.
    raw_signal = (0.6 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) * liq_gate) * vol_gate

    # Final Rank output for cross-sectional stability and beta-neutral book execution.
    return RANK(raw_signal)