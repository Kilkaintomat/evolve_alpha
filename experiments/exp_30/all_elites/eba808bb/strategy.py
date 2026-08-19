from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Beta-neutralization to isolate idiosyncratic alpha
    # 250-bar window provides stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - (SHIFT(beta, 1) * mkt)

    # Microstructure reversal: overnight gap and intraday return
    # Capture mean-reversion behavior on intraday scales
    overnight_reversal = -(o / SHIFT(c, 1) - 1)
    intraday_reversal = -(c / o - 1)
    
    # Combine reversal components with idiosyncratic residual returns
    # Focus on the most recent 5-bar window to keep signal responsive
    reversal_signal = overnight_reversal + intraday_reversal + resid_ret

    # Normalize liquidity using rank-based turnover to avoid outliers
    # This helps focus the signal on liquid, efficiently-traded names
    liq_factor = RANK(turnover.rolling(20).median())
    combined_signal = reversal_signal * liq_factor

    # Apply a tighter 10-bar DECAYLINEAR to improve information horizon
    # and match the intraday alpha decay, reducing signal turnover
    smoothed_signal = DECAYLINEAR(combined_signal, 10)

    # Final cross-sectional ZSCORE to stabilize relative ranking
    # for long-only portfolio construction
    return ZSCORE(smoothed_signal)