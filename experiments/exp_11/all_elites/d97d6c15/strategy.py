from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR, LOG, TS_SUM, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume, and returns
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Compute Parkinson range volatility using stable log differences
    # Captures the daily micro-volatility band of each security
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 40)  # 40-bar baseline range-volatility
    
    # 3. Estimate market beta with a 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    
    # 4. Compute beta-residualized stock returns to extract clean company-specific progress
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 5. Measure volume-weighted path pressure (close location value scaled by relative volume)
    denom = (high_px - low_px).where((high_px - low_px) > 0)
    clv = ((close_px - low_px) - (high_px - close_px)) / denom
    vol_weight = volume / (TS_MEAN(volume, 63) + 1e-8)
    accumulation_score = TS_SUM(clv * vol_weight, 63)
    
    # 6. Construct Amihud Illiquidity proxy
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    
    # 7. Signed liquid breakouts: scale Amihud factor by the direction of accumulation
    # This rewards illiquid risers and penalizes illiquid fallers
    signed_amihud = amihud_factor * SIGN(accumulation_score)
    
    # 8. Regularize the interaction using ZSCORE to reduce turnover and extreme outliers
    liquidity_score = ZSCORE(accumulation_score) * ZSCORE(signed_amihud)
    
    # 9. Construct volume-conditioned path protection friction penalty
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-8)
    friction_penalty = rolling_vol * vol_surge
    
    # 10. Extract macro indicators (USDRUB and Brent crude) using first-column slicing
    usdrub = panel["usdrub"].unstack("secid").iloc[:, 0]
    brent = panel["brent"].unstack("secid").iloc[:, 0]
    
    # 11. Compute smooth macro trends over a 10-bar EMA and 5-bar shift
    usd_smooth = EMA(usdrub, 10)
    brent_smooth = EMA(brent, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # 12. Normalize macro changes over a rolling 126-bar window to prevent regime drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 13. Define the commodity petroruble regime (positive when USD rises and Brent falls)
    macro_regime = usd_clean - brent_clean
    
    # 14. Estimate individual asset sensitivity to the USD exchange rate
    usd_beta = REGBETA(res_ret, usd_change, 126)
    
    # 15. Create the macro-tilted factor by scaling stock currency sensitivity by the current regime
    macro_tilt = usd_beta.mul(macro_regime, axis=0)
    
    # 16. Combine components in ranked space with standard friction penalty deduction
    liquidity_breakout = RANK(liquidity_score) - 0.5 * RANK(friction_penalty)
    blended_factor = RANK(liquidity_breakout) + RANK(macro_tilt)
    
    # 17. Apply a 65-bar DECAYLINEAR filter directly to smooth the high-frequency signals and keep turnover low
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 65)
    
    return RANK(smoothed_ranks)