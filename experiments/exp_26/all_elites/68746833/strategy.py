from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: Extended decay to 360 days to dampen short-term noise
    # Volume-conviction weighting filters for institutional momentum
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 360) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 360)

    # 2. Intraday vs Overnight Drift Decomposition: Capturing market microstructure
    # Captures sentiment shifts distinct from daily momentum
    intraday = (close / open_p) - 1.0
    overnight = (open_p / close_prev) - 1.0
    gap_signal = ZSCORE(intraday - overnight)

    # 3. Liquidity-Adjusted Volatility Gate: Parkinson range normalized by relative turnover
    # Filters high-volatility, low-liquidity names to improve execution and stability
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    # Normalized gate: penalizes volatility, rewards liquidity
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) / (liq_ratio + 1e-9))

    # 4. Signal synthesis with weighted ZSCORE balancing
    # Balancing momentum trend and microstructure gaps for diversified returns
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * gap_signal) * vol_liq_gate

    # 5. Final cross-sectional ranking
    # RANK ensures stable distribution for the beta-neutral book projection
    return RANK(raw_signal)