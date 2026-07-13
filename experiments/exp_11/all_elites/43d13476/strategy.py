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
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Extract macro indicators safely using cross-sectional mean (exogenous series)
    # Taking the mean across columns extracts the single unified index time-series
    usdrub = panel["usdrub"].unstack("secid").mean(axis=1)
    brent = panel["brent"].unstack("secid").mean(axis=1)
    
    # 3. Estimate market beta with a 63-bar rolling window to isolate idiosyncratic returns
    # Quarterly window balances estimation stability with recent regime updates
    beta = REGBETA(ret, mkt_ret, 63)
    
    # 4. Compute beta-residualized stock returns to extract clean company-specific progress
    # Shifting the beta prevents look-ahead bias on contemporaneous market moves
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 5. Path-Quality: construct stable cumulative residual prices using registered TS_MEAN
    # Standardizing residuals by rolling volatility prevents scale drift across regimes
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    res_price = TS_MEAN(std_res_ret, 126) * 126
    
    # 6. Compute smooth macro trends over a 15-bar EMA and 5-bar shift (DELTA)
    usd_change = DELTA(EMA(usdrub, 15), 5)
    brent_change = DELTA(EMA(brent, 15), 5)
    
    # 7. Normalize macro changes over rolling window to prevent regime drift without look-ahead
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 8. Define petroruble regime (positive when USD rises and Brent falls)
    macro_regime = usd_clean - brent_clean
    
    # 9. Estimate individual asset sensitivity to macro changes (tightened to 63-bar window for faster adaptation)
    usd_beta = REGBETA(res_ret, usd_change, 63)
    brent_beta = REGBETA(res_ret, brent_change, 63)
    joint_macro_beta = usd_beta - brent_beta
    
    # 10. Create the macro-tilted factor by safely scaling stock currency sensitivity by the current regime
    macro_tilt = joint_macro_beta.mul(macro_regime, axis=0)
    
    # 11. Construct signed Amihud Illiquidity factor to capture directional liquidity-driven price impact
    # High residual price (up-trend) with high illiquidity carries a premium
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    signed_amihud = SIGN(res_price) * amihud_factor

    # 12. Extract dividend yield carry channel (slow, highly robust structural carry)
    # Filling NaNs with 0 ensures assets without dividends are ranked neutrally
    div_yield = panel["div_yield"].unstack("secid")
    div_yield_clean = div_yield.fillna(0.0).where(close_px.notna())
    
    # 13. Blend components using static weights to avoid flat-weight rank-volatility dilution
    # We apply robust NaN-handling by filling active stocks with neutral 0.0 to prevent signal dropping
    active_mask = close_px.notna()
    
    norm_path = ZSCORE(RANK(res_price)).fillna(0.0).where(active_mask)
    norm_macro = ZSCORE(RANK(macro_tilt)).fillna(0.0).where(active_mask)
    norm_amihud = ZSCORE(RANK(signed_amihud)).fillna(0.0).where(active_mask)
    norm_div = ZSCORE(RANK(div_yield_clean)).fillna(0.0).where(active_mask)
    
    # Static weights reflecting predictive power and style diversity (Path Quality dominates, Carry is secondary)
    blended_factor = (
        0.35 * norm_path + 
        0.25 * norm_macro + 
        0.20 * norm_amihud + 
        0.20 * norm_div
    )
    
    # 14. Apply optimized 82-bar linear decay filter to dramatically lower turnover the slow-ranking way
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 82)
    
    # 15. Final rank transformation to secure smooth cross-sectional distribution
    return RANK(smoothed_ranks)