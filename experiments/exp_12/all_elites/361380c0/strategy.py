from __future__ import annotations

import pandas as pd

from helper import (
    DECAYLINEAR,
    ZSCORE,
    RANK,
    REGBETA,
    TS_RANK,
    TS_MEAN,
    SHIFT
)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume and market return series from panel
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    
    # 2. Daily returns based on VWAP to capture institutional execution prices
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # 3. Estimate rolling beta to the market over a robust 250-bar window
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    
    # 4. Extract market-neutral residual returns using lagged beta to avoid lookahead
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # 5. Build cumulative idiosyncratic price series via summation
    resid_price = resid_ret.cumsum()
    
    # 6. Normalize volume using a robust 120-day rolling percentile rank
    vol_rank_120 = TS_RANK(volume, 120)
    
    # 7. Extract the overnight gap return (open/prior close - 1) and smooth it over 21 days
    prior_close = SHIFT(close_price, 1)
    overnight_gap = (open_price / prior_close.where(prior_close > 0)).fillna(1.0) - 1.0
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    # Use cross-sectional Z-scores instead of SIGN to preserve continuous magnitude information
    gap_strength = ZSCORE(smoothed_gap)
    
    # 8. Accumulate the trend signals over multiple horizons (60 to 250 bars)
    blend = None
    horizons = (60, 90, 120, 180, 250)
    
    for lag in horizons:
        # Deviation of market-neutral price from its moving average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma
        
        # Condition trend deviation with volume rank and the continuous gap strength indicator
        conditioned_signal = trend_dev * vol_rank_120 * gap_strength
        
        # Standardize cross-sectionally to keep signals comparable across different horizons
        scaled_signal = ZSCORE(conditioned_signal)
        
        blend = scaled_signal if blend is None else blend + scaled_signal
        
    # 9. Compute the average standardized score across horizons
    avg_score = blend / float(len(horizons))
    
    # 10. Smooth the final rank with an extended 60-day DECAYLINEAR filter to heavily suppress turnover
    smoothed_factor = DECAYLINEAR(avg_score, 60)
    
    # 11. Return continuous cross-sectional rankings
    return RANK(smoothed_factor)