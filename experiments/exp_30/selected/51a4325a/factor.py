from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Residual Momentum: captures idiosyncratic drift over 60 bars
    # REGBETA captures the market-linked component
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta * mkt_ret
    momentum = resid_ret.rolling(60).mean()

    # 2. Overnight Gap Reversal: (Open / Close_t-1) - 1
    # Gap spikes often revert; we use this as a negative signal component
    gap = (o / prev_c.replace(0, 1e-6)) - 1.0
    
    # 3. Combine signals: Residual momentum provides the trend, 
    # gap provides a microstructure reversal filter
    # We sign-flip the gap to capture mean-reversion
    raw_signal = momentum - (ZSCORE(gap) * 0.5)

    # 4. DECAYLINEAR smoothing (60 bars) to enforce persistence and reduce churn
    # This addresses the high turnover regularizer penalty observed in lineage
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional ranking
    return ZSCORE(smoothed_signal)