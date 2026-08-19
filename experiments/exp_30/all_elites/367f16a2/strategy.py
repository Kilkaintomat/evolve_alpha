from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # Calculate residual returns to isolate stock-specific alpha
    # Using 250 bars for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Implement Amihud liquidity ratio: |ret| / value
    # Lower Amihud values represent more liquid assets, filtering noise
    # Adding small epsilon to avoid division by zero
    amihud = abs(ret) / (value + 1e-9)
    
    # Momentum component: 60-bar residual return trend
    # We apply NEGATE as the RankIC was negative, suggesting a reversal-heavy regime
    raw_signal = - (res_ret.rolling(60).mean() / (amihud.rolling(60).mean() + 1e-9))

    # Apply 250-bar DECAYLINEAR to ensure long-term structural persistence
    # This drastically reduces signal turnover by prioritizing slower, stable trends
    smoothed_signal = DECAYLINEAR(raw_signal, 250)

    # Rank and ZSCORE for cross-sectional stability
    return ZSCORE(RANK(smoothed_signal))