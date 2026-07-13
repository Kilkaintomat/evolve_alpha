from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_RANK, TS_MEAN, TS_STD, SHIFT, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary base series from wide frames
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    
    # Calculate clean daily returns of vwap
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # Estimate rolling 250-day beta to clean market-wide movements
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    
    # Calculate pure idiosyncratic residual returns 
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # Microstructure gap: overnight return (open vs previous day close)
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price / prior_close.where(prior_close > 0.0) - 1.0
    
    # Standardize the scale of the overnight gap via cross-sectional RANK to stabilize the interactive bounds
    gap_rank = RANK(overnight_gap)
    
    # Smooth volume surge over a 120-day baseline to capture structural liquidity shifts
    long_vol_ma = TS_MEAN(volume, 120)
    vol_surge = volume / long_vol_ma.where(long_vol_ma > 0)
    # Normalise volume surges cross-sectionally to range [0, 1]
    vol_surge_rank = RANK(vol_surge)
    
    # Blend microstructure and liquidity: higher volume confirming strong price gaps
    interaction_condition = RANK(gap_rank * vol_surge_rank)
    
    blend = None
    # Set robust low-frequency horizons to target medium-to-long term trends
    horizons = (60, 90, 120, 180, 250)
    
    for lag in horizons:
        # Rather than unstable cumulative sum, use rolling z-score of residual returns to model trend deviations
        rolling_mean = TS_MEAN(resid_ret, lag)
        rolling_std = TS_STD(resid_ret, lag)
        resid_zscore = (resid_ret - rolling_mean) / rolling_std.where(rolling_std > 0, 1.0)
        
        # Condition residual momentum z-score on normalized micro-liquidity interaction signal
        conditioned_signal = resid_zscore * interaction_condition
        
        # Accumulate cross-sectional ranks directly to preserve rank alignment across horizons
        sig_rank = RANK(conditioned_signal)
        blend = sig_rank if blend is None else blend + sig_rank
        
    # Average accumulated rankings to form raw cross-sectional ranking
    avg_rank = RANK(blend / float(len(horizons)))
    
    # Smooth final rating with a 120-day EMA (ranked first) to aggressively suppress turnover while preserving signal strength
    smoothed_factor = EMA(avg_rank, 120)
    
    # Final cross-sectional ranking output
    return RANK(smoothed_factor)