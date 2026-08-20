from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure spread proxy with LOG bound to handle outliers
    # LOG transformation makes the signal stable against extreme volatility days
    spread_proxy = LOG(1.0 + (high / low - 1.0) ** 2)

    # Abnormal volume calculation with LOG to prevent extreme spikes in liquidity
    avg_vol = TS_MEAN(volume, 60)
    abnormal_vol = LOG(1.0 + volume / (avg_vol + 1e-9))

    # Raw liquidity-driven reversal signal
    raw_signal = -1.0 * spread_proxy * abnormal_vol

    # Beta-neutralize the raw signal by subtracting the market-correlated component
    # REGBETA captures the sensitivity to market returns; subtracting it leaves residual alpha
    beta = REGBETA(raw_signal, mkt_ret, 60)
    residual_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # Use a long-term DECAYLINEAR smoothing (150 bars) to enforce persistence and lower turnover
    # This reduces signal churn, which is critical for long-only books with 3bp costs
    smoothed_signal = DECAYLINEAR(residual_signal, 150)

    # Final cross-sectional normalization to ensure stable ranking across the universe
    return ZSCORE(smoothed_signal)