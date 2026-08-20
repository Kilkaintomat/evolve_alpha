from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    imoex_turnover = panel['value'].unstack('secid').mean(axis=1)

    # 1. Hybrid Trend Momentum: Combine 60-day and 120-day decay-weighted returns
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = 0.4 * DECAYLINEAR(ret * vol_conviction, 60) + 0.6 * DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Intraday Pressure: Combined microstructure reversion and overnight gap
    # Combining to simplify synthesis and capture cumulative intraday liquidity friction
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_pressure = -0.5 * micro_reversion + 0.5 * overnight_gap

    # 3. Liquidity-Beta Mechanism: Correlation of stock turnover with market-wide turnover
    # Captures risk associated with institutional liquidity shocks
    liq_beta = TS_CORR(turnover, imoex_turnover.reindex(turnover.index, axis=0), 60)
    
    # 4. Volatility Gate: Parkinson range decay-weighted volatility filter
    # Applied selectively to the reversal component to dampen noise-driven trades
    parkinson = (np.log(high) - np.log(low)).pow(2)
    vol_gate = 1.0 / (1.0 + RANK(DECAYLINEAR(parkinson.pow(0.5), 60)))

    # 5. Signal Synthesis: Using RANK for cross-sectional robustness
    # Combining trend, pressure, and liquidity beta
    raw_signal = RANK(trend) + 0.5 * RANK(intraday_pressure) * vol_gate - 0.3 * RANK(liq_beta)

    # 6. Persistence Filtering: 30-day EMA to reduce turnover and churn
    # Longer window addresses high turnover (94.8) and improves recency consistency
    smoothed_signal = EMA(raw_signal, 30)

    # Final cross-sectional ranking
    return RANK(smoothed_signal)