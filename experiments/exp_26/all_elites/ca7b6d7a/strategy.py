from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close_prev = SHIFT(close, 1)

    # 1. Volatility-weighted overnight gap: capture alpha from overnight information
    # Using volume weighting to ensure we only signal on significant overnight moves
    gap = (open_p / (close_prev + 1e-9)) - 1
    gap_vol_adj = gap * (turnover / (turnover.rolling(20).mean() + 1e-9))

    # 2. Lead-lag alpha: captures cross-sectional reaction to lagged market shocks
    # This mechanism identifies stocks that follow the market with a lag
    mkt_lag = SHIFT(mkt_ret, 1)
    lead_lag = ret.mul(mkt_lag, axis=0)
    
    # Residualize lead-lag and gap components against market beta
    # This ensures the signal is beta-neutral and focuses on idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252)
    res_lead_lag = lead_lag - (beta * mkt_ret)
    res_gap = gap_vol_adj - (beta * mkt_ret)

    # 3. Liquidity conditioning: Normalize using a longer turnover sum
    # This identifies stocks with sustained abnormal interest rather than transient volume spikes
    abnormal_vol = ZSCORE(turnover / (TS_SUM(turnover, 60) / 60 + 1e-9))

    # 4. Integrate components into a refined alpha factor
    # Combine the lead-lag alpha with the volatility-weighted gap
    signal = (res_lead_lag + res_gap) * abnormal_vol

    # 5. Long-term smoothing: Increasing EMA to 120 reduces signal churn
    # This significantly lowers the regularized turnover cost while maintaining consistency
    smoothed = EMA(signal, 120)

    # 6. Return standardized cross-sectional ranking
    return ZSCORE(smoothed)