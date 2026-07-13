from __future__ import annotations

import pandas as pd
import numpy as np

from helper import (
    DECAYLINEAR,
    ZSCORE,
    RANK,
    REGBETA,
    TS_RANK,
    TS_MEAN,
    TS_STD,
    SHIFT,
    SIGN,
    EMA,
    DELTA,
    LOG
)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract unstacked matrices from wide-format panel
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    high_price = panel["high"].unstack("secid")
    low_price = panel["low"].unstack("secid")
    
    # 2. Extract macro context (USDRUB) to identify FX deprecation/inflation regimes
    usdrub = panel["usdrub"].groupby(level="begin").first()
    usdrub_trend = SIGN(DELTA(usdrub, 21))  # 1-month direction of USD/RUB
    
    # 3. Compute VWAP returns and build dynamic rolling market-beta
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    beta = REGBETA(vwap_ret, mkt_ret, 120)  # Slow window to avoid over-adjusting
    
    # 4. Extract market-neutral residual returns using lagged beta to avoid lookahead
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    
    # 5. Build cumulative idiosyncratic price series for trend-following computations
    resid_price = resid_ret.cumsum()
    
    # 6. Construct robust Amihud Illiquidity using turnover instead of nominal value
    # Absolute residual return divided by turnover (smoothed to avoid daily spikes)
    abs_resid_ret = resid_ret.abs()
    smooth_turnover = TS_MEAN(turnover, 5).where(turnover > 0).fillna(1e-5)
    amihud_robust = abs_resid_ret / smooth_turnover
    amihud_rank = RANK(TS_MEAN(amihud_robust, 21))
    
    # 7. Parkinson range volatility as an indicator of intraday noise/pressure
    raw_parkinson = LOG(high_price / low_price.where(low_price > 0))
    vol_rank_120 = TS_RANK(raw_parkinson, 120)
    vol_multiplier = 1.1 - (vol_rank_120 / 120.0)  # De-scale high-volatility names
    
    # 8. Extract overnight gap return and standardize cross-sectionally
    prior_close = SHIFT(close_price, 1)
    overnight_gap = open_price / prior_close.where(prior_close > 0) - 1.0
    smoothed_gap = TS_MEAN(overnight_gap, 21)
    standardized_gap = RANK(smoothed_gap) - 0.5
    
    # 9. Accumulate multi-horizon trend signals conditioned on liquidity and volatility
    blend = None
    horizons = (40, 60, 90, 120, 180)
    
    # Combine variables using rank additions to prevent extreme skewness
    # We scale down momentum when illiquidity is high to avoid trading expensive names
    liquidity_conditioning = 1.2 - (amihud_rank / 100.0)  # Scale down illiquid names
    
    for lag in horizons:
        # Compute deviation of market-neutral price from its trailing moving average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma
        
        # Scale deviation by rolling standard deviation to normalize magnitude across assets
        trend_scale = TS_STD(trend_dev, lag)
        normalized_trend = trend_dev / trend_scale.where(trend_scale > 0)
        
        # Combine trend with standardized gap, volatility bounds, and dynamic liquidity conditioning
        # USDRUB trend shifts the weight towards more liquid/illiquid segments based on macro regime
        conditioned_signal = (
            normalized_trend * 
            vol_multiplier * 
            (1.0 + 0.4 * standardized_gap) * 
            liquidity_conditioning
        )
        
        # Accumulate horizon signals
        blend = conditioned_signal if blend is None else blend + conditioned_signal
        
    # 10. Compute average standardized score across horizons
    avg_score = blend / float(len(horizons))
    
    # 11. Apply slow 100-day linear decay filter to minimize annual turnover
    smoothed_factor = DECAYLINEAR(avg_score, 100)
    
    # 12. Return continuous cross-sectional rankings
    return RANK(smoothed_factor)