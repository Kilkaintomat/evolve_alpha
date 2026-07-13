from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, ZSCORE, REGBETA, TS_RANK, TS_MEAN, SHIFT, SIGN, TS_STD, LOG, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, volume, and value series
    # Using unstacked wide frames to allow cross-sectional and rolling operators
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    high_price = panel["high"].unstack("secid")
    low_price = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # 2. Calculate Parkinson range volatility to capture intraday noise/pressure
    # Log of High over Low provides a more robust estimator of intraday range volatility than simple close returns
    raw_parkinson = LOG(high_price / low_price.where(low_price > 0))
    parkinson_rank = RANK(raw_parkinson)
    # Smooth range volatility over a trailing 21-day window to capture structural regime changes
    smoothed_parkinson = TS_MEAN(parkinson_rank, 21)
    
    # 3. Process volume and normalized overnight gap components
    vol_rank = TS_RANK(volume, 120)
    prior_close = SHIFT(close_price, 1)
    # Normalized overnight gap: overnight percentage return prevents raw nominal price level distortion
    overnight_gap_pct = (open_price - prior_close) / prior_close.where(prior_close > 0)
    # Smooth overnight gap over 21 days for persistent directional sentiment
    smoothed_gap = TS_MEAN(overnight_gap_pct, 21)
    gap_rank = RANK(smoothed_gap)
    
    # Combine volume, overnight gaps, and range volatility using rank addition to avoid outlier multiplication peaks
    conditioning_multiplier = RANK(vol_rank + gap_rank + smoothed_parkinson)
    
    # 4. Construct a liquidity-based core: Amihud Illiquidity (abs_ret / value)
    abs_ret = ret.abs()
    # Prevent division by zero in value with a conservative floor
    safe_value = value.where(value > 1000.0).fillna(1000.0)
    amihud = abs_ret / safe_value
    
    # 5. Multi-horizon liquidity change calculation with continuous correlation feedback
    blend = None
    horizons = (20, 60, 90, 120, 180)
    
    # Calculate volume-return correlation over 60 days to sign the liquidity pressure continuously
    # Replacing binary SIGN with continuous RANK to eliminate regime-flip execution churn
    vol_ret_corr = TS_CORR(ret, volume, 60).fillna(0.0)
    signed_liquidity_regime = RANK(vol_ret_corr)
    
    for lag in horizons:
        # Current illiquidity relative to its historical rolling average
        amihud_ma = TS_MEAN(amihud, lag)
        # Avoid division by zero
        amihud_ma_safe = amihud_ma.where(amihud_ma > 0).fillna(1e-8)
        # Deviation ratio: values > 1 imply abnormal illiquidity
        amihud_deviation = amihud / amihud_ma_safe
        
        # Multiply abnormal illiquidity by conditioning and sign by return-volume feedback
        # This captures liquidity-induced dislocations across multiple execution windows
        conditioned_signal = amihud_deviation * conditioning_multiplier * signed_liquidity_regime
        
        # Standardize the horizon signals cross-sectionally using RANK
        sig_ranked = RANK(conditioned_signal)
        
        # Accumulate scores across horizons
        blend = sig_ranked if blend is None else blend + sig_ranked
        
    # 6. Average across illiquidity/volume horizons
    avg_signal = blend / float(len(horizons))
    
    # 7. Smooth the final factor with an 80-day EMA to maximize recency RankICIR while slashing turnover penalty
    smoothed_factor = EMA(avg_signal, 80)
    
    # Return the final daily cross-sectional ranking
    return RANK(smoothed_factor)