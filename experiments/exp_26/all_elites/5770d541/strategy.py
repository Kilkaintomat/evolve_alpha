from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, CORR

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
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Lead-Lag Alpha: Correlation between stock returns and lagged market returns 
    # Captures delayed response to market information.
    lead_lag = CORR(ret, mkt_ret.shift(1), 60)

    # 2. Long-term Trend Momentum: 252-day decay to increase structural persistence 
    # Persistence reduces churn.
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 3. Microstructure: Median-based Amihud liquidity impact 
    # Using median stabilizes against extreme daily liquidity spikes.
    amihud = ret.abs() / (turnover + 1e-9)
    amihud_stable = amihud.rolling(20).median()
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0) * RANK(amihud_stable)

    # 4. Volatility Gate: Parkinson dampener
    # Suppresses noise in unstable regimes.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.85))

    # 5. Signal Synthesis: Components Z-scored for orthogonal projection compatibility
    # Combined signals offer exposure to both diffusion (lead-lag) and liquidity frictions.
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(lead_lag) + 0.3 * ZSCORE(micro_reversion)) * vol_gate

    # Final output as RANK ensures consistency in cross-sectional distribution
    return RANK(raw_signal)