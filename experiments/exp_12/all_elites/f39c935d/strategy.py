from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_RANK, TS_MEAN, SHIFT, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary base series from wide frames
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    value = panel["value"].unstack("secid")
    raw_ret = panel["ret"].unstack("secid")
    
    # Calculate clean daily returns of vwap
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # Estimate rolling 250-day beta to clean market-wide movements
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    
    # Calculate pure idiosyncratic residual returns and their cumulative path
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()
    
    # Alternative Liquidity Proxy: Calculate Amihud Illiquidity with floor to avoid zero-division
    absolute_return = raw_ret.abs()
    rub_value = value.where(value > 0.0, 1.0)
    amihud_illiquidity = absolute_return / rub_value
    
    # Smooth the illiquidity proxy over a 120-day window to maintain stable regime classification
    illiquid_rank = TS_RANK(amihud_illiquidity, 120)
    
    # Microstructure gap: overnight return (open vs previous day close)
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price / prior_close.where(prior_close > 0.0) - 1.0
    
    # Smooth gap over 120 days inside TS_RANK to avoid high-frequency noise from short windows
    gap_rank = TS_RANK(overnight_gap, 120)
    
    # Center gap rank around zero to establish positive (long) and negative (short) pressure directions
    centered_gap = gap_rank - 0.5
    
    blend = None
    # Set robust low-frequency horizons to target medium-to-long term trends
    horizons = (60, 90, 120, 180, 250)
    
    for lag in horizons:
        # Deviation of residual cumulative price from its rolling average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma
        
        # Condition residual momentum on centered overnight gap and smoothed illiquidity
        conditioned_signal = trend_dev * illiquid_rank * centered_gap
        
        # Accumulate cross-sectional ranks directly to preserve rank alignment across horizons
        sig_rank = RANK(conditioned_signal)
        blend = sig_rank if blend is None else blend + sig_rank
        
    # Average accumulated rankings
    avg_rank = blend / float(len(horizons))
    
    # Smooth final rating with a 60-day EMA to suppress turnover while maintaining signal strength
    smoothed_factor = EMA(avg_rank, 60)
    
    # Final cross-sectional ranking output
    return RANK(smoothed_factor)