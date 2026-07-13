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
    # 1. Extract raw price, volume, value, and market returns
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Extract macro indicators safely using single-column indexing to prevent duplicate computations
    usdrub_raw = panel["usdrub"].unstack("secid")
    brent_raw = panel["brent"].unstack("secid")
    usdrub = usdrub_raw.iloc[:, 0]
    brent = brent_raw.iloc[:, 0]
    
    # 3. Compute Parkinson-style daily range volatility using stable log differences
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 40)
    
    # 4. Estimate market beta with a 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    
    # 5. Compute beta-residualized stock returns to extract clean company-specific progress
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 6. Path-Quality: construct stable cumulative residual prices using registered TS_MEAN
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    res_price = TS_MEAN(std_res_ret, 126) * 126
    
    # 7. VWAP Pressure trend: Decouples the factor from standard price momentum styles
    vwap_pressure = (close_px - vwap) / (vwap + 1e-8)
    vwap_trend = TS_MEAN(vwap_pressure, 40)
    
    # 8. Compute smooth macro trends over a 15-bar EMA and 5-bar shift (DELTA)
    usd_change = DELTA(EMA(usdrub, 15), 5)
    brent_change = DELTA(EMA(brent, 15), 5)
    
    # 9. Corrected: Normalize macro changes over rolling window to prevent regime drift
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

    # 14. Overnight vs Intraday Decomposition to extract execution alpha (normalized by range volatility)
    overnight_gap = (open_px - close_px.shift(1)) / (close_px.shift(1) + 1e-8)
    intraday_range = (close_px - open_px) / (open_px + 1e-8)
    overnight_alpha = TS_MEAN(overnight_gap - intraday_range, 40) / (rolling_vol + 1e-5)
    
    # 15. Blend components dynamically using cross-sectional rank Z-scores
    norm_path = ZSCORE(RANK(res_price))
    norm_vwap = ZSCORE(RANK(vwap_trend))
    norm_amihud = ZSCORE(RANK(signed_amihud))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_overnight = ZSCORE(RANK(overnight_alpha))
    
    # 15b. Dynamically weight components based on their cross-sectional spread volatility to avoid rigidity
    # We calculate the standard deviation of each z-scored component per bar to scale their relative importance
    vol_path = TS_MEAN(TS_STD(norm_path, 21), 63) + 1e-5
    vol_vwap = TS_MEAN(TS_STD(norm_vwap, 21), 63) + 1e-5
    vol_amihud = TS_MEAN(TS_STD(norm_amihud, 21), 63) + 1e-5
    vol_macro = TS_MEAN(TS_STD(norm_macro, 21), 63) + 1e-5
    vol_overnight = TS_MEAN(TS_STD(norm_overnight, 21), 63) + 1e-5
    
    total_vol = vol_path + vol_vwap + vol_amihud + vol_macro + vol_overnight
    
    # Apply dynamically scaled weights favoring high-dispersion channels
    w_path = vol_path / total_vol
    w_vwap = vol_vwap / total_vol
    w_amihud = vol_amihud / total_vol
    w_macro = vol_macro / total_vol
    w_overnight = vol_overnight / total_vol
    
    blended_factor = (
        w_path * norm_path + 
        w_vwap * norm_vwap + 
        w_amihud * norm_amihud + 
        w_macro * norm_macro + 
        w_overnight * norm_overnight
    )
    
    # 16. Apply optimized 55-bar linear decay filter to capture faster signals (low turnover allows this room)
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 55)
    
    # 17. Wrap the final output back in RANK to fix any distribution distortions
    return RANK(smoothed_ranks)