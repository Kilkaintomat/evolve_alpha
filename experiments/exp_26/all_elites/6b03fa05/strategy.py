from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')

    # 1. Liquidity-Aware Momentum: Syncing window to 120d to improve stability
    # Amihud proxy filters out noise spikes that drive premature turnover.
    amihud = (ret.abs() / (value + 1e-6)).rolling(120).mean()
    vol_conviction = vol / (TS_MEAN(vol, 120) + 1e-9) * (1.0 / (1.0 + RANK(amihud)))
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Risk-Adjusted Volatility Dampener: Parkinson range to capture idiosyncratic risk
    # Using a 120-day rolling window to match the momentum lookback for consistency.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(120).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson)

    # 3. Liquidity-Conditioned Microstructure Filter:
    # Weighting the reversion signal by actual turnover ratio to isolate liquidity-driven price anomalies.
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    cond_reversion = micro_reversion * (1.0 + RANK(turnover_ratio))

    # 4. Signal Synthesis: Blending components with trend-adaptive scaling.
    # Removed double-application of vol_gate to prevent over-dampening in low-vol regimes.
    raw_signal = (0.7 * ZSCORE(trend) - 0.2 * ZSCORE(cond_reversion)) * vol_gate

    # 5. Output: Final ranking preserved for execution stability.
    return RANK(raw_signal)