from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = adj_c.pct_change(fill_method=None)

    # 1. Beta-Residualized Momentum
    # Use a longer window for beta to improve stability against noisy market returns
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(res_ret, 20)

    # 2. Amihud Liquidity (smoothed)
    # Use rolling mean to dampen spikes and reduce signal churn
    illiquidity = (ret.abs() / (val + 1e-6))
    amihud = TS_MEAN(RANK(illiquidity), 20)
    
    # 3. 5-Day Mean Reversion
    # Replacing high-churn overnight gaps with a structural short-term mean-reversion factor
    mr_5d = -(c / c.shift(5) - 1.0)

    # 4. Composite signal construction
    # Combined signals focus on residual momentum, liquidity, and mean reversion
    raw_signal = RANK(mom) - amihud + RANK(mr_5d)

    # 5. Final smoothing for turnover regularization
    # Increased window to 20 to target the 0.9 rank autocorrelation zone
    return DECAYLINEAR(ZSCORE(raw_signal), 20)