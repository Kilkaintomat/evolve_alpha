from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Liquidity-Aware Momentum: Using Amihud-scaled volume to filter institutional conviction
    # Amihud proxy (ret/value) filters out noise spikes that drive premature turnover.
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9) * (1.0 / (1.0 + RANK(amihud)))
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Volatility Dampener: Parkinson range to capture intraday noise
    # Linear application is used to avoid over-suppressing alpha as seen in prior squared variants.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson)

    # 3. Liquidity-Modulated Microstructure Filter:
    # Weight is reduced to 0.15 and modulated by vol_gate to only trigger when markets revert meaningfully.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Signal Synthesis: Blending components with volatility regime modulation
    # ZSCORE normalization maintains cross-sectional stability for the beta-neutral book.
    raw_signal = (0.7 * ZSCORE(trend) - 0.15 * ZSCORE(micro_reversion) * vol_gate) * vol_gate

    # 5. Output: Final ranking preserved for execution stability.
    return RANK(raw_signal)