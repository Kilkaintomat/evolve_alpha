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
    
    # 4. Standardize residual returns to prevent multi-regime scale distortion
    # Using a 63-bar rolling standard deviation with a rolling-mean fallback for robust scaling
    res_vol = TS_STD(res_ret, 63)
    mean_vol = TS_MEAN(res_vol, 63).fillna(0.02)
    stable_res_vol = res_vol.fillna(mean_vol) + 1e-5
    std_res_ret = res_ret / stable_res_vol
    
    # 5. Construct asset-specific idiosyncratic price paths using standardized returns
    res_px = (1.0 + std_res_ret * 0.01).cumprod()
    
    # 6. Compute proximity to the 252-day (1-year) residual price peak
    rolling_max = TS_MAX(res_px, 252)
    proximity = res_px / (rolling_max + 1e-5)
    
    # 7. Formulate a Volume Surge factor normalized against quarterly volume levels
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-5)
    
    # 8. Interact volume surge with inverse volatility to identify low-volatility liquidity anomalies
    liquidity_surge = vol_surge / (stable_res_vol + 1e-5)
    
    # 9. Extract smoothed short-term changes in macro variables using 10-day EMAs
    usd_change = DELTA(EMA(usdrub, 10), 5)
    brent_change = DELTA(EMA(brent, 10), 5)
    
    # 10. Define longer-term macro regime trends (63-day horizon)
    usd_trend = EMA(usd_change, 63)
    brent_trend = EMA(brent_change, 63)
    
    # 11. Calculate asset-specific sensitivities to the USD exchange rate
    usd_beta = REGBETA(res_ret, usd_change, 126)
    
    # 12. Construct the petroruble conditioning macro variable
    macro_regime = ZSCORE(usd_trend) - ZSCORE(brent_trend)
    
    # 13. Scale the USD sensitivities of individual assets by the macro regime
    macro_alignment = usd_beta.mul(macro_regime, axis=0)
    
    # 14. Combine the structural breakout and macro alignment via cross-sectional Z-scores
    # Incorporates the volume-volatility interaction factor alongside macro alignment
    breakout_factor = ZSCORE(proximity * liquidity_surge)
    macro_factor = ZSCORE(macro_alignment)
    joint_factor = breakout_factor + macro_factor
    
    # 15. Apply a slow 60-bar linear decay filter to suppress transaction costs
    # Extended from 50 to 60 bars to further optimize the net-of-turnover fitness metric
    smoothed_factor = DECAYLINEAR(RANK(joint_factor), 60)
    
    return RANK(smoothed_factor)