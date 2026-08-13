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
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 252-day decay for high institutional persistence
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Regime-Switching Coefficient: dampen trend during negative market phases
    mkt_regime = (mkt_ret.rolling(60).mean().shift(1) > 0).astype(float)
    trend = trend * (0.5 + 0.5 * mkt_regime)

    # 3. Short-term Reversion: 10-day mean return to capture microstructure exhaustion
    reversal = -1.0 * ret.rolling(10).mean()

    # 4. Microstructure: Close-to-VWAP divergence interacted with Amihud liquidity impact
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    micro_signal = micro_reversion * (1.0 + RANK(amihud))

    # 5. Volatility and Liquidity Dampener: Parkinson range and relative turnover
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 252) + 1e-9)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))

    # 6. Signal Synthesis: Combining trend, reversal, and microstructure
    # ZSCORE ensures robust cross-sectional balancing
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(reversal) - 0.2 * ZSCORE(micro_signal)) * vol_liq_gate

    # 7. Final Ranking: Beta-Neutral ready
    # Ensures a neutral cross-sectional distribution for the orthogonal projection
    return RANK(raw_signal)