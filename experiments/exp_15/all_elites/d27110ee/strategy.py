from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core dataframes for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-Residualization: focus on idiosyncratic return trend
    # Use 252-bar estimation window for a stable beta estimate
    beta = REGBETA(ret, mkt_ret, 252)
    # Residualize returns to strip out market-beta noise
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Liquidity weighting via volume rank
    # Using TS_RANK instead of Amihud to avoid epsilon/instability issues
    # This weights signals by relative market participation/conviction
    liq_score = TS_RANK(vol, 60)
    
    # 3. Combine idiosyncratic trend with liquidity conviction
    trend_signal = resid_ret * liq_score
    
    # 4. Long-term smoothing: 252-bar DECAYLINEAR
    # Enforcing 'slow and smooth' dynamics to minimize churn and transaction costs
    # This window choice targets high signal persistence for the long-only book
    factor = DECAYLINEAR(trend_signal, 252)
    
    # Return the wide cross-sectional factor matrix
    return factor