from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 180-day DECAYLINEAR for persistent signal
    # Use turnover-weighted returns to ensure signals reflect liquidity-backed conviction
    vol_mean = TS_MEAN(vol, 60)
    vol_ratio = vol / (vol_mean + 1e-9)
    trend = DECAYLINEAR(ret * vol_ratio, 180)

    # 2. Liquidity Shock: Differentiate high/low liquidity regimes
    # Normalize turnover to 60-day stats to highlight regime-local liquidity anomalies
    liq_mean = turnover.rolling(60).mean()
    liq_std = turnover.rolling(60).std()
    liq_shock = (turnover - liq_mean) / (liq_std + 1e-9)

    # 3. Volatility Gate: Non-linear threshold-based scaling using Parkinson range
    # Parkinson range provides a cleaner volatility estimate than simple std-dev
    log_range = (np.log(high) - np.log(low)).pow(2)
    parkinson = log_range.rolling(60).mean().pow(0.5)
    # Apply non-linear threshold: penalize extreme volatility regimes more aggressively
    vol_gate = 1.0 / (1.0 + (RANK(parkinson) ** 2))

    # 4. Microstructure Filter: Close-to-VWAP divergence
    # Adds a mean-reverting microstructure component to hedge against momentum extremes
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine trend, liquidity shock, and microstructure
    # ZSCORE ensures consistent cross-sectional distribution for beta-neutral projection
    raw_signal = (0.6 * ZSCORE(trend) + 0.2 * ZSCORE(liq_shock) - 0.2 * ZSCORE(micro_reversion)) * vol_gate

    # 6. Final Ranking for Beta-Neutral book execution
    # RANK ensures a neutral cross-sectional distribution, essential for the harness
    return RANK(raw_signal)