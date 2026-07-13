from __future__ import annotations

import pandas as pd

from helper import (
    DECAYLINEAR,
    ZSCORE,
    RANK,
    REGBETA,
    TS_RANK,
    TS_MEAN,
    SHIFT,
    SIGN
)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract price, volume and market return matrices
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    volume = panel["volume"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    
    # 2. Compute VWAP daily returns
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    
    # 3. Estimate rolling beta to the market (250-bar window)
    beta = REGBETA(vwap_ret, mkt_ret, 250)
    
    # 4. Extract market-neutral residual returns using lagged beta to prevent lookahead
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # 5. Build cumulative idiosyncratic price series via rolling sum
    resid_price = resid_ret.cumsum()
    
    # 6. Normalize volume using a robust 120-day rolling percentile rank
    vol_rank_120 = TS_RANK(volume, 120)
    
    # 7. Extract the overnight gap direction smoothed over 21 days
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price - prior_close
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    gap_direction = SIGN(smoothed_gap)
    
    # 8. Accumulate the signals over multiple horizons using cross-sectional Z-scores
    # This preserves relative trend strength across horizons before the final rank
    blend = None
    horizons = (60, 90, 120, 180, 250)
    
    for lag in horizons:
        # Compute absolute deviation of market-neutral price from its moving average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma
        
        # Force microstructural conditioning (volume rank and gap direction)
        conditioned_signal = trend_dev * vol_rank_120 * gap_direction
        
        # Standarize cross-sectionally to keep magnitude info comparable across scopes
        scaled_signal = ZSCORE(conditioned_signal)
        
        blend = scaled_signal if blend is None else blend + scaled_signal
        
    # 9. Compute the average standardized score across horizons
    avg_score = blend / float(len(horizons))
    
    # 10. Smooth the final rank with a 30-day DECAYLINEAR filter to suppress turnover
    smoothed_factor = DECAYLINEAR(avg_score, 30)
    
    # 11. Return continuous cross-sectional rankings
    return RANK(smoothed_factor)