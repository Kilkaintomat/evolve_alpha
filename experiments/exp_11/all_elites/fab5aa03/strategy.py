from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR, LOG, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume, value, and market returns
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Extract macro indicators safely from the first column
    usdrub_raw = panel["usdrub"].unstack("secid")
    brent_raw = panel["brent"].unstack("secid")
    usdrub = usdrub_raw.iloc[:, 0]
    brent = brent_raw.iloc[:, 0]
    
    # 3. Compute Parkinson-style daily range volatility using stable log differences
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 40)  # 40-bar baseline range-volatility
    
    # 4. Estimate market beta with a 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    
    # 5. Compute beta-residualized stock returns to extract clean company-specific progress
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 6. Replace brittle rolling.sum with a prefix-safe TS_MEAN-derived cumulative path quality
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    res_price = TS_MEAN(std_res_ret, 126) * 126  # Safe alternative to rolling().sum()
    
    # 7. VWAP pressure: measure intraday close location relative to volume-weighted average price
    # This mitigates the high style correlation driven by pure close-to-close momentum
    vwap_pressure = (close_px - vwap) / (vwap + 1e-8)
    vwap_trend = TS_MEAN(vwap_pressure, 40)
    
    # 8. Construct volume-conditioned path protection using normalized volume surge
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-8)
    friction_penalty = rolling_vol * vol_surge
    
    # 9. Compute smooth macro trends over a 10-bar EMA and 5-bar shift
    usd_smooth = EMA(usdrub, 10)
    brent_smooth = EMA(brent, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # 10. Normalize macro changes over rolling window to prevent regime drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 11. Define petroruble regime (positive when USD rises and Brent falls)
    macro_regime = usd_clean - brent_clean
    
    # 12. Estimate individual asset sensitivity to the USD changes (shortened to 63 bars for responsiveness)
    usd_beta = REGBETA(res_ret, usd_change, 63)
    
    # 13. Create the macro-tilted factor by safely scaling stock currency sensitivity by the current regime
    macro_tilt = usd_beta.mul(macro_regime, axis=0)
    
    # 14. Construct signed Amihud Illiquidity factor to capture directional liquidity-driven price impact
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    signed_amihud = SIGN(res_price) * amihud_factor
    
    # 15. Blend components dynamically using cross-sectional rank Z-scores
    # VWAP pressure replaces raw price momentum to suppress style_max_corr
    norm_path = ZSCORE(RANK(vwap_trend))
    norm_amihud = ZSCORE(RANK(signed_amihud))
    norm_friction = ZSCORE(RANK(friction_penalty))
    norm_macro = ZSCORE(RANK(macro_tilt))
    
    blended_factor = norm_path + 0.5 * norm_amihud - 0.5 * norm_friction + norm_macro
    
    # 16. Apply optimized 52-bar linear decay filter to minimize transaction costs
    # No outer RANK wrapper is applied to avoid scaling collapse
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 52)
    
    return smoothed_ranks