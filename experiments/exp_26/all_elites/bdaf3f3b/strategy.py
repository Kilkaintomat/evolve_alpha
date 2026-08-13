from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data for local cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: Increased decay to 180 days to prioritize structural conviction over transient noise
    vol_conv = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 180)

    # 2. Reversion Component: 252-day return reversal to anchor momentum against extreme trends
    reversal = -1.0 * (close / close.shift(252) - 1.0)

    # 3. Microstructure: Close-to-VWAP divergence captures mean-reversion at finer scales
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Volatility Gate: Parkinson range used as a dampener to avoid high-volatility liquidity traps
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(1.5))

    # 5. Signal Synthesis: Balanced combination of momentum, mean-reversion, and long-term reversal
    # ZSCORE normalization allows the components to be combined effectively without one dominating the scale
    raw_signal = (0.5 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion) + 0.2 * ZSCORE(reversal)) * vol_gate

    # 6. Final Ranking: Ensures a stationary distribution suitable for beta-neutral projection
    return RANK(raw_signal)