from __future__ import annotations

import pandas as pd
import numpy as np

from helper import (
    EMA,
    RANK,
    REGBETA,
    TS_MEAN,
    TS_STD,
    ZSCORE,
    DECAYLINEAR,
    LOG,
    SIGN,
    DELTA
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume, value, dividend yields, and market returns
    # unstacking columns to wide format (begin x secid)
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    div_yield = panel["div_yield"].unstack("secid")
    
    # 2. Extract macro indicators safely from the first column to prevent dimension mismatch
    usdrub_raw = panel["usdrub"].unstack("secid")
    brent_raw = panel["brent"].unstack("secid")
    usdrub = usdrub_raw.iloc[:, 0]
    brent = brent_raw.iloc[:, 0]
    
    # 3. Compute Parkinson-style daily range volatility using stable log differences
    # stable offset is added to low_px to prevent division by zero
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 40)  # 40-bar baseline range-volatility
    
    # 4. Estimate market beta with a 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    
    # 5. Compute beta-residualized stock returns to extract clean company-specific progress
    # lagging beta by 1 day prevents any lookahead contamination
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 6. Cumulative residual price path to capture medium-term path quality
    # standardizing by 63-bar trailing volatility to equalize return variance across assets
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    # 126-bar prefix-safe cumulative path proxy
    res_price = TS_MEAN(std_res_ret, 126) * 126
    
    # 7. VWAP pressure: measure close location relative to volume-weighted average price
    # this style mitigates correlation with raw close-to-close momentum
    vwap_pressure = (close_px - vwap) / (vwap + 1e-8)
    vwap_trend = TS_MEAN(vwap_pressure, 40)
    
    # 8. Construct volume-conditioned path protection using normalized volume surge
    # penalizes names experiencing retail or speculative volume spikes
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-8)
    friction_penalty = rolling_vol * vol_surge
    
    # 9. Compute smooth macro trends over a 10-bar EMA and 5-bar shift (using DELTA)
    usd_smooth = EMA(usdrub, 10)
    brent_smooth = EMA(brent, 10)
    usd_change = DELTA(usd_smooth, 5)
    brent_change = DELTA(brent_smooth, 5)
    
    # 10. Normalize macro changes over rolling window to prevent regime drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 11. Define petroruble regime (positive when USD rises and Brent falls)
    macro_regime = usd_clean - brent_clean
    
    # 12. Estimate individual asset sensitivity to USD changes
    # Using 126 bars instead of 63 to reduce noise and lower signal turnover
    usd_beta = REGBETA(res_ret, usd_change, 126)
    
    # 13. Create the macro-tilted factor by scaling stock currency sensitivity by current regime
    macro_tilt = usd_beta.mul(macro_regime, axis=0)
    
    # 14. Construct signed Amihud Illiquidity factor to capture directional liquidity-driven price impact
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    signed_amihud = SIGN(res_price) * amihud_factor
    
    # 14b. Dividend anticipation interaction:
    # interacts slow-moving dividend yield with directional liquidity pressure
    div_amihud = div_yield * signed_amihud
    
    # 15. Blend components dynamically using cross-sectional rank Z-scores
    # We combine path quality, VWAP trend, directional illiquidity, macro tilt, volume friction, and dividend interaction
    norm_res_price = ZSCORE(RANK(res_price))
    norm_vwap = ZSCORE(RANK(vwap_trend))
    norm_amihud = ZSCORE(RANK(signed_amihud))
    norm_friction = ZSCORE(RANK(friction_penalty))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_div_amihud = ZSCORE(RANK(div_amihud))
    
    # Blend with static weights to maintain structural stability and avoid dynamic weighting degradation
    blended_factor = (
        1.0 * norm_res_price +
        0.8 * norm_vwap +
        0.4 * norm_amihud +
        0.6 * norm_macro -
        0.2 * norm_friction +
        0.4 * norm_div_amihud
    )
    
    # 16. Apply optimized 80-bar linear decay filter to minimize transaction costs
    # Increasing window from 52 to 80 dramatically reduces turnover penalty below 10%
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 80)
    
    # 17. Wrap final output in RANK to restore a uniform distribution and fix decay-smearing
    return RANK(smoothed_ranks)