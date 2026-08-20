from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Intraday vs Overnight gap
    # Captures microstructure frictions missed by daily aggregates
    intraday = (close / (open_p + 1e-9)) - 1
    overnight = (open_p / (close.shift(1) + 1e-9)) - 1
    micro_signal = intraday - overnight

    # 2. Path Quality: Distance to 252-day high
    # Rewards stocks exhibiting strength through consistent uptrends
    dist_to_high = close / (TS_MAX(close, 252) + 1e-9)

    # 3. Market Regime: Continuous trend indicator
    # Replaces binary switch with tanh for smoother factor transitions
    mkt_trend = (EMA(mkt_ret, 60) - EMA(mkt_ret, 252))
    regime_filter = np.tanh(mkt_trend * 100)

    # 4. Constructing raw alpha signal
    # Interaction of liquidity-impacted gaps and trend strength
    raw_signal = (RANK(micro_signal) * RANK(dist_to_high)) * regime_filter

    # 5. Market Neutralization
    # Residualize against beta to extract idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 250)
    resid_alpha = raw_signal - (beta.shift(1) * mkt_ret)

    # 6. Smoothing: Increase to 300 days to prioritize turnover constraints
    # Lower churn is critical given the fitness turnover penalty
    final_alpha = EMA(resid_alpha, 300)

    # Return final cross-sectional rank
    return RANK(final_alpha)