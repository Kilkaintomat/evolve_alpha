from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate beta-residual return to focus on idiosyncratic signals
    # Using 252-day window to capture stable market relations
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Create a 60-day momentum signal to replace high-churn short-term triggers
    # Longer lookback aligns with persistent alpha rather than noise
    signal = resid_ret.rolling(60, min_periods=30).mean()

    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover
    # This directly targets the signal_turnover_ann penalty
    smoothed_signal = DECAYLINEAR(signal, 60)

    # Standardize cross-sectionally to ensure comparability across the universe
    # ZSCORE is preferred over raw values to handle varying volatility scales
    return ZSCORE(smoothed_signal)