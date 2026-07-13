from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_RANK, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base series from the panel to wide frames
    vwap = panel["vwap"].unstack("secid")
    value = panel["value"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    
    # Calculate return of vwap cleanly
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # Estimate rolling 250-day beta to remove market-wide moves
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    
    # Pure idiosyncratic residual returns
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()
    
    # Overnight pricing pressure gap: open vs previous day close
    prev_close = SHIFT(close_price, 1)
    gap_return = open_price / prev_close.where(prev_close > 0) - 1.0
    
    # Convert gap to a trailing rank over 120 days to slow the signal down and reduce turnover
    gap_rank = TS_RANK(gap_return, 120)
    # Center gap rank around 0 to act as a directional sign filter
    centered_gap = gap_rank - 0.5
    
    # Amihud Illiquidity proxy: absolute return divided by ruble turnover value
    abs_ret = ret.abs()
    amihud = abs_ret / value.where(value > 0)
    # Trailing 120-day rank of illiquidity
    illiquidity_rank = TS_RANK(amihud, 120)
    
    blend = None
    # Robust low-frequency horizons to target medium-to-long term trends
    horizons = (60, 120, 250)
    
    for lag in horizons:
        # Deviation of residual cumulative price from its rolling average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma
        
        # Condition residual momentum on both illiquidity status and directional overnight gap
        conditioned_signal = trend_dev * illiquidity_rank * centered_gap
        
        # Accumulate numeric signals directly instead of nested ranks
        blend = conditioned_signal if blend is None else blend + conditioned_signal
        
    # Average conditioned signal calculation
    avg_signal = blend / float(len(horizons))
    
    # Convert the raw blended signal to a cross-sectional rank before smoothing
    avg_rank = RANK(avg_signal)
    
    # Smooth the resulting rank with a 45-day EMA to drive down turnover and ensure execution stability
    smoothed_factor = EMA(avg_rank, 45)
    
    # Final cross-sectional ranking output
    return RANK(smoothed_factor)