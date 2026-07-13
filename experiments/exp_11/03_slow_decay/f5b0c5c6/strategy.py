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
    TS_CORR
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame: 
    # 1. Unstack essential price, volume, value, and macro indicators into wide format
    # Wide-form representation guarantees index alignment and protects against look-ahead discrepancies
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    div_yield = panel["div_yield"].unstack("secid")
    
    # 2. Extract macro indicators globally (since they are identical per name, keeping them wide preserves alignment)
    usdrub_raw = panel["usdrub"].unstack("secid")
    brent_raw = panel["brent"].unstack("secid")
    
    # 3. Compute Parkinson daily range volatility to represent basic market structure noise (63-bar window)
    # Log high-low ratios offer a cleaner volatility estimate than close-to-close returns
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 63)
    norm_vol = ZSCORE(RANK(rolling_vol))
    
    # 4. Overnight-Intraday gap reversal component (Conditioned Reversal)
    # Exploits execution differences between market opening gaps and intraday ranges
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)
    gap_reversal = ZSCORE(RANK(overnight_ret)) - ZSCORE(RANK(intraday_ret))
    conditioned_reversal = gap_reversal * (norm_vol + 1.5)
    smooth_reversal = TS_MEAN(conditioned_reversal, 63) # Slowed to 63 bars to fit low-turnover target
    norm_reversal = ZSCORE(RANK(smooth_reversal))
    
    # 5. VWAP Pricing Pressure Trend
    # Captures institutional buying/selling pressure relative to volume-weighted execution targets
    vwap_pressure = (adj_close - vwap) / (vwap + 1e-8)
    vwap_trend = TS_MEAN(vwap_pressure, 63) # Smoothed to 63 bars to control signal decay
    norm_vwap = ZSCORE(RANK(vwap_trend))
    
    # 6. Isolate clean beta-residualized stock returns (75-bar rolling beta estimation)
    # Removing market beta ensures the final alpha is truly idiosyncratic and uncorrelated to IMOEX
    beta = REGBETA(ret, mkt_ret, 75)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 7. Construct robust cumulative path representation for idiosyncratic return flow
    # Standardizing residual returns prevents high-volatility names from dominating the trend
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    res_price = TS_MEAN(std_res_ret, 126) * 126 # Safe, non-leaking proxy for long-term residual trend
    
    # 8. Signed Amihud Illiquidity (Interplay of liquidity and idiosyncratic price path)
    # Captures directional liquidity-driven price impact where illiquid stocks premium behaves asymmetrically
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    signed_amihud = SIGN(res_price) * amihud_factor
    norm_amihud = ZSCORE(RANK(signed_amihud))
    
    # 9. Model global macro regime changes (USDRUB and Brent changes normalized over 126 bars)
    # Normalization prevents regime drift and aligns the two divergent macro asset scales
    usd_smooth = EMA(usdrub_raw, 10)
    brent_smooth = EMA(brent_raw, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    macro_regime = usd_clean - brent_clean
    
    # 10. Estimate robust macro-sensitivities using bounded TS_CORR
    # TS_CORR limits sensitivities within [-1, 1], ensuring stable ranking contributions during macro shocks
    usd_corr = TS_CORR(res_ret, usd_change, 126)
    brent_corr = TS_CORR(res_ret, brent_change, 126)
    macro_tilt = (usd_corr - brent_corr) * macro_regime
    norm_macro = ZSCORE(RANK(macro_tilt))
    
    # 11. Dividend yield value anchor (Orthogonal, slow, low-turnover value mechanism)
    # Helps capture carrying-friendly premium and dividend anticipation anomalies before ex-dates
    norm_div_yield = ZSCORE(RANK(div_yield))
    
    # 12. Volume-conditioned frictional risk penalty
    # Penalizes names experiencing high-volume spikes combined with high-volatility to avoid crowd crashes
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-8)
    friction_penalty = rolling_vol * vol_surge
    norm_friction = ZSCORE(RANK(friction_penalty))
    
    # 13. Blend components dynamically using cross-sectional Z-scores
    # Weighted to prioritize high-capacity slow signals while maintaining low style correlation
    blended_factor = (
        0.8 * norm_vwap + 
        0.4 * norm_reversal + 
        0.6 * norm_amihud + 
        0.8 * norm_macro + 
        0.4 * norm_div_yield - 
        0.2 * norm_friction
    )
    
    # 14. Apply an 82-bar decay filter to smooth rankings and slash the annual turnover penalty
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 82)
    
    # 15. Wrap with final RANK to ensure flat, uniform cross-sectional weights over time
    return RANK(smoothed_ranks)