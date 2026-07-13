from __future__ import annotations

import pandas as pd

from helper import RANK, ZSCORE, TS_MEAN, TS_MAX, TS_STD, EMA, REGBETA, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract stock daily returns, volumes, and market benchmark returns
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    
    # 2. Extract macro series: USD/RUB exchange rate and Brent crude prices
    usdrub = panel["usdrub"].unstack("secid").mean(axis=1)
    brent = panel["brent"].unstack("secid").mean(axis=1)
    
    # 3. Estimate rolling beta to the market index over a quarterly (63-bar) window
    # Shifting by 1 bar prevents contemporaneous look-ahead leakage
    mkt_beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - mkt_beta.shift(1) * mkt_ret
    
    # 4. Standardize residual returns by rolling volatility before constructing synthetic price path
    # This prevents historical scale distortion where high-volatility epochs dominate proximity signals
    res_vol = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_vol
    res_px = std_res_ret.fillna(0.0).cumsum()
    
    # 5. Compute proximity to the 252-day (1-year) residual price peak
    rolling_max = TS_MAX(res_px, 252)
    proximity = res_px - rolling_max  # Since cumulative sum is used, difference acts as proximity
    
    # 6. Formulate a Volume Surge factor normalized against quarterly volume levels
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-5)
    
    # 7. Extract smoothed short-term changes in macro variables using 10-day EMAs
    usd_change = DELTA(EMA(usdrub, 10), 5)
    brent_change = DELTA(EMA(brent, 10), 5)
    
    # 8. Define longer-term macro regime trends (63-day horizon)
    usd_trend = EMA(usd_change, 63)
    brent_trend = EMA(brent_change, 63)
    
    # 9. Calculate asset-specific sensitivities to both USD and Brent crude
    usd_beta = REGBETA(res_ret, usd_change, 126)
    brent_beta = REGBETA(res_ret, brent_change, 126)
    
    # 10. Construct the petroruble conditioning macro variable
    macro_regime = ZSCORE(usd_trend) - ZSCORE(brent_trend)
    
    # 11. Scale combined USD and Brent sensitivities of individual assets by the macro regime
    joint_macro_beta = usd_beta - brent_beta
    macro_alignment = joint_macro_beta.mul(macro_regime, axis=0)
    
    # 12. Combine the structural breakout and macro alignment via cross-sectional Z-scores
    # This prevents statistical scale distortions and maintains rank integrity
    breakout_factor = ZSCORE(proximity * vol_surge)
    macro_factor = ZSCORE(macro_alignment)
    joint_factor = breakout_factor + macro_factor
    
    # 13. Apply a slow 65-bar linear decay filter to suppress transaction costs
    # This keeps turnover extremely low while preserving ranking quality
    smoothed_factor = DECAYLINEAR(RANK(joint_factor), 65)
    
    return RANK(smoothed_factor)