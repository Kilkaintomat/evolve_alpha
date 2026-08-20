from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Lead-Lag Alpha: Captures delayed market information diffusion
    # Using 60 days to balance signal strength and turnover
    lead_lag = CORR(ret, mkt_ret.shift(1), 60)

    # 2. Long-term Trend Momentum: 252-day decay for structural persistence
    # Vol-conviction scales trend by relative activity
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 3. Microstructure: Liquidity-adjusted reversion
    # Switched to 60-bar EMA to reduce turnover volatility
    amihud = ret.abs() / (turnover + 1e-9)
    amihud_stable = EMA(amihud, 60)
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0) * RANK(amihud_stable)

    # 4. Adaptive Vol-of-Vol Gate: Penalizes regimes of changing noise
    # Parkinson range represents true volatility; its STD acts as a stability gate
    log_range = (np.log(high) - np.log(low)).pow(2)
    parkinson = log_range.rolling(60).mean().pow(0.5)
    vol_of_vol = TS_STD(parkinson, 20)
    vol_gate = 1.0 / (1.0 + RANK(vol_of_vol).pow(0.5))

    # 5. Signal Synthesis: Combined components with adaptive vol-of-vol gating
    # Z-scoring ensures balanced contributions to the final ranking
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(lead_lag) + 0.3 * ZSCORE(micro_reversion)) * vol_gate

    # Final ranking for stable cross-sectional positioning
    return RANK(raw_signal)