from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-residualization to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Overnight vs Intraday components for microstructure analysis
    overnight_ret = (o / SHIFT(c, 1)) - 1
    intraday_ret = (c / o) - 1
    
    # 3. Volume-weighted VWAP-Close divergence
    # Scale pressure by relative volume to emphasize significant liquidity events
    vol_norm = vol / vol.rolling(60).median()
    pressure = ((c / v) - 1) * vol_norm

    # 4. Reversal signal combined with residualized returns
    # Focus on mean reversion of microstructure pressure and idiosyncratic trends
    raw_alpha = -(overnight_ret + intraday_ret + pressure + res_ret)

    # 5. Volatility normalization using 60-bar median to stabilize regimes
    parkinson_vol = (h / l).rolling(60).median()
    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)

    # 6. Low-pass filter for persistence and turnover management
    # Increased decay window to 100 to reduce churn and transaction costs
    smoothed_alpha = DECAYLINEAR(scaled_alpha, 100)

    # 7. Final cross-sectional ZSCORE to produce the ranking
    return ZSCORE(smoothed_alpha)