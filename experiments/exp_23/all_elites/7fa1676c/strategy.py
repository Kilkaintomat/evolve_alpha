from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_MEAN, RANK, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to wide format to facilitate cross-sectional ops
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # 1. Capture Microstructure Frictions: Amihud-style illiquidity proxy
    # We use |ret|/value to identify price moves that occur with low liquidity support.
    # Adding 1e-9 to prevent division by zero.
    amihud = ret.abs() / (val + 1e-9)
    # Rank internally to normalize the measure of illiquidity
    illiquidity_rank = RANK(amihud)
    
    # 2. Capture Momentum: 20-day return momentum
    momentum = c / SHIFT(c, 20) - 1
    
    # 3. Combine momentum with illiquidity pressure
    # We look for price trends validated by or diverging from liquidity events
    raw_signal = momentum * illiquidity_rank
    
    # 4. Macro-conditioning: Multiply by USDRUB trend to lean into FX-risk regimes
    # This filters for trends that align with macro volatility in the currency market
    usd_trend = (usd - SHIFT(usd, 20)) / SHIFT(usd, 20).abs()
    conditioned_signal = raw_signal * usd_trend
    
    # 5. Smooth the signal over 40 days to significantly reduce turnover
    # DECAYLINEAR provides a higher weight to recent information while curbing churn
    smoothed_signal = DECAYLINEAR(conditioned_signal, 40)
    
    # 6. Apply ZSCORE to the output to ensure the factor is cross-sectionally neutral
    # This helps in reducing style bias and making the factor easier to combine later
    return ZSCORE(smoothed_signal)