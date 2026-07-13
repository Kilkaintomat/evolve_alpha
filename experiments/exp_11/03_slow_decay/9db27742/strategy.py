from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR, LOG, SIGN, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame: 
    # 1. Extract raw price, volume, value, vwap, and market returns
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    vwap_px = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Extract macro indicators safely using fast single-column indexing (avoiding redundant means)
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
    
    # 6. Path-Quality / Breakout metric: construct stable cumulative residual prices using registered TS_MEAN
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    res_price = TS_MEAN(std_res_ret, 126) * 126
    
    # 7. Construct volume-conditioned path protection using normalized volume surge
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-8)
    friction_penalty = rolling_vol * vol_surge
    
    # 8. Compute smooth macro trends over a 10-bar EMA and 5-bar shift (DELTA)
    usd_change = DELTA(EMA(usdrub, 10), 5)
    brent_change = DELTA(EMA(brent, 10), 5)
    
    # 9. Corrected: Normalize macro changes over rolling window to prevent regime drift (using rolling time-series operators)
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 10. Define petroruble regime (positive when USD rises and Brent falls)
    macro_regime = usd_clean - brent_clean
    
    # 11. Estimate individual asset sensitivity to the USD and Brent changes (dual-macro exposure)
    usd_beta = REGBETA(res_ret, usd_change, 126)
    brent_beta = REGBETA(res_ret, brent_change, 126)
    joint_macro_beta = usd_beta - brent_beta
    
    # 12. Create the macro-tilted factor by safely scaling stock currency sensitivity by the current regime
    macro_tilt = joint_macro_beta.mul(macro_regime, axis=0)
    
    # 13. Construct signed Amihud Illiquidity factor to capture directional liquidity-driven price impact
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    signed_amihud = SIGN(res_price) * amihud_factor

    # 14. Construct VWAP Pressure metric to reduce style correlation with pure price trend
    vwap_pressure = (close_px - vwap_px) / (vwap_px + 1e-8)
    smooth_vwap_pressure = TS_MEAN(vwap_pressure, 40)

    # 15. New Mechanism: Overnight vs Intraday Decomposition to extract non-momentum execution alpha
    # Overnight gap return normalized by range volatility
    overnight_gap = (open_px - close_px.shift(1)) / (close_px.shift(1) + 1e-8)
    intraday_range = (close_px - open_px) / (open_px + 1e-8)
    overnight_alpha = TS_MEAN(overnight_gap - intraday_range, 40)
    
    # 16. Blend components dynamically using cross-sectional rank Z-scores
    norm_path = ZSCORE(RANK(res_price))
    norm_vwap = ZSCORE(RANK(smooth_vwap_pressure))
    norm_amihud = ZSCORE(RANK(signed_amihud))
    norm_friction = ZSCORE(RANK(friction_penalty))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_overnight = ZSCORE(RANK(overnight_alpha))
    
    # Balanced model blending: combining structural, liquidity, macro-tilted, execution pressure, and overnight gaps
    blended_factor = (
        0.4 * norm_path + 
        0.4 * norm_vwap + 
        0.4 * norm_amihud - 
        0.4 * norm_friction + 
        0.8 * norm_macro + 
        0.4 * norm_overnight
    )
    
    # 17. Apply optimized 55-bar linear decay filter to minimize transaction costs while retaining responsiveness
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 55)
    
    return RANK(smoothed_ranks)