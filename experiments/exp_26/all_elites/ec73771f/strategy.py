from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Beta-Residualized Trend: Use 60d EMA to capture conviction, 252d DECAYLINEAR for persistence
    # Residualizing against mkt_ret ensures the trend is stock-specific
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(residual_ret * vol_conviction, 252)

    # 2. Liquidity-Adjusted Microstructure Reversion: Use Amihud-based scaling
    # Amihud (abs(ret)/value) identifies illiquid names prone to noise-driven reversals
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    micro_reversion = (close / (vwap + 1e-9) - 1.0) / (amihud + 1e-6)

    # 3. Volatility Dampener: Parkinson range dampened by quantiles
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(0.5))

    # 4. Signal Synthesis: Combine using normalized cross-sectional weights
    # Emphasizing the residual trend (0.8) while hedging with dampened micro-reversion (-0.2)
    raw_signal = (0.8 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion)) * vol_gate

    # 5. Output: Final ranking with EMA smoothing to reduce churn/turnover
    # EMA with span=5 provides a necessary buffer against transient signal spikes
    return RANK(EMA(raw_signal, 5))