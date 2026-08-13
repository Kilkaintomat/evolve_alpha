from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Structural Alpha: Amihud Illiquidity (120d) to capture liquidity risk premiums
    amihud = (ret.abs() / (value + 1e-9)).rolling(120).mean()

    # 2. Trend Momentum: 252-day DECAYLINEAR for high persistence and lower churn
    # Extended window reduces turnover regularizer impact as per turnover_reduction insight
    vol_conviction = EMA(vol, 252) / (TS_MEAN(vol, 252) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 3. Path Quality: R-squared of trend to differentiate from simple momentum
    trend_quality = RSQUARE_T(ret, 120)

    # 4. Sentiment Decomposition: Overnight gap (open/close) vs Intraday
    gap_signal = ZSCORE((open_p / close_prev - 1.0) - (close / open_p - 1.0))

    # 5. Volatility Filter: 60d Parkinson to penalize high-idiosyncratic-risk names
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Signal Synthesis: Combine momentum, gap, and liquidity friction
    # Quality-weighted momentum reduces style correlation and improves stability
    raw_signal = (0.5 * ZSCORE(trend) * RANK(trend_quality) + 0.3 * gap_signal - 0.2 * ZSCORE(amihud)) * vol_gate

    # Return final ranked output for beta-neutral execution
    return RANK(raw_signal)