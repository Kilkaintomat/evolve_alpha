from __future__ import annotations

import pandas as pd
from helper import (
    RANK, ZSCORE, TS_MAX, TS_MIN, DELTA, 
    CORR, REGBETA, SIGNEDPOWER, TS_MEAN
)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data for wide-format cross-sectional operations
    # VWAP is used as the representative price for divergence calculations
    vwap = panel["vwap"].unstack("secid")
    # Adjusted close for return and beta calculations to handle corporate actions
    adj_c = panel["adj_close"].unstack("secid")
    # High and Low for the channel positioning (RSV) logic
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    # Turnover to detect volume support or exhaustion
    turnover = panel["turnover"].unstack("secid")
    # Market return for residualization
    mkt_ret = panel["mkt_ret"].unstack("secid")
    # Individual asset returns
    ret = panel["ret"].unstack("secid")

    # 1. Price Channel Position (RSV): 50-bar window for faster responsiveness than the rigid 100-bar parent
    rsv_num = vwap - TS_MIN(lo, 50)
    rsv_den = TS_MAX(h, 50) - TS_MIN(lo, 50) + 1e-12
    rsv = rsv_num / rsv_den
    
    # 2. Momentum Velocity: Measure the rate of change in the channel position
    # Using DELTA(10) captures the move over roughly one trading day
    velocity = DELTA(rsv, 10)
    
    # 3. Price-Volume Divergence: Identify exhaustion where price moves without volume support
    # A negative correlation between price change and turnover surge signals weakness
    divergence = CORR(vwap, turnover, 20)

    # 4. Market Neutralization: Estimate trailing beta and calculate the residual component of the velocity
    # This aligns the factor with the market-beta-residual target used for fitness scoring
    beta = REGBETA(ret, mkt_ret, 250)
    # Shift(1) to ensure causality (beta known at t, applied to mkt_ret at t)
    residual_ret = ret - beta.shift(1) * mkt_ret
    # Use the residual return to anchor the momentum component
    resid_momentum = TS_MEAN(residual_ret, 10)

    # 5. Non-linear Combination: Combine components using ZSCORE to standardize scales
    # Apply SIGNEDPOWER to dampen extreme values and prevent outlier dominance
    raw_signal = ZSCORE(rsv) + ZSCORE(velocity) - ZSCORE(divergence) + ZSCORE(resid_momentum)
    dampened_signal = SIGNEDPOWER(raw_signal, 0.5)

    # 6. Final Ranking: Ensure uniform distribution for B2 tail membership selection
    return RANK(dampened_signal)