from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Returns for residualization and momentum
    ret = adj_c.pct_change(fill_method=None)

    # 1. Beta-Residualized Momentum
    # Estimate beta to remove market exposure, ensuring pure idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(res_ret, 20)

    # 2. Parkinson Volatility for dampening
    # Captures intraday range to filter lottery stocks and noise
    parkinson = np.log(h / l) ** 2
    vol_damp = EMA(parkinson, 20) ** 0.5

    # 3. Overnight Gap and Amihud Liquidity
    # Gap captures overnight sentiment; Amihud penalizes illiquidity
    gap = (o / c.shift(1)) - 1.0
    amihud = (ret.abs() / (val + 1e-6))
    
    # 4. Regime Interaction
    # Use SIGN of USDRUB trend for robust regime conditioning
    usd_trend = np.sign(EMA(usdrub.pct_change(fill_method=None), 60))

    # 5. Composite signal construction
    # Combine momentum, gap, and liquidity, dampened by Parkinson vol
    raw_signal = (RANK(mom) + RANK(gap) - RANK(amihud)) * usd_trend
    dampened_signal = raw_signal / (vol_damp + 1e-9)

    # 6. Final smoothing
    # Shorten decay window to 5 to prioritize responsiveness over excessive smoothness
    return DECAYLINEAR(ZSCORE(dampened_signal), 5)