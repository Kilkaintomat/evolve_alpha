from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_MEAN, DECAYLINEAR, RANK, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and handle missing values for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Momentum: 20-day price trend
    price_trend = (c - SHIFT(c, 20)) / (SHIFT(c, 20) + 1e-12)

    # 2. Intraday pressure: Price vs VWAP deviation
    # Deviation from VWAP helps identify stocks trading at local extremes vs volume
    price_vwap_dev = (c / (vwap + 1e-12)) - 1.0

    # 3. Macro regime switch: Use sign of the trend instead of linear value
    # This creates a more stable binary regime filter
    usd_trend = SIGN((usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-12))

    # 4. Amihud liquidity normalization
    # Stocks with high price impact should be penalized for lower liquidity quality
    amihud = (ret.abs() / (value + 1e-12)).rolling(20).mean()
    liquidity_factor = 1.0 / (1.0 + amihud * 1e6)

    # Combine components: Momentum * VWAP Deviation * Macro Regime * Liquidity
    raw_signal = price_trend * price_vwap_dev * usd_trend * liquidity_factor

    # 5. Apply smoothing to reduce signal turnover (20-day window)
    # A shorter window improves responsiveness over the previous 60-day lag
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # 6. Cross-sectional ranking
    # Final ranking for the long-only strategy
    return RANK(smoothed_signal)