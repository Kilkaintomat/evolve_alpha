from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR, LOG, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume, value, and returns data fields
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Compute Parkinson range volatility using log high/low ratios
    # This measures the daily noise band of each security
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 40)  # 40-bar baseline range-volatility
    
    # 3. Estimate market beta with a 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    
    # 4. Compute beta-residualized stock returns to extract clean company-specific movements
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 5. Measure Amihud Illiquidity over a 63-bar window
    # Absolute residual returns divided by trading value to capture liquidity-driven pricing pressure
    amihud = (res_ret.abs() * 1e6) / (value + 1e-8)
    amihud_score = TS_MEAN(amihud, 63)
    
    # 6. Construct volume-conditioned path protection penalty
    # Low-volatility trend structures are favored; volume-driven volatility spikes denote structural friction
    vol_surge = volume / (TS_MEAN(volume, 63) + 1e-8)
    friction_penalty = rolling_vol * vol_surge
    
    # 7. Extract macro indicators (USDRUB and Brent crude) using efficient first-column slicing
    # Slicing avoids redundant cross-sectional mean calculations across securities
    usdrub = panel["usdrub"].unstack("secid").iloc[:, 0]
    brent = panel["brent"].unstack("secid").iloc[:, 0]
    
    # 8. Compute smooth macro trends over a 10-bar EMA and 5-bar shift
    usd_smooth = EMA(usdrub, 10)
    brent_smooth = EMA(brent, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # 9. Normalize macro changes over a rolling 126-bar window to prevent regime drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 10. Define the commodity petroruble regime (positive when USD rises relative to Brent)
    macro_regime = usd_clean - brent_clean
    
    # 11. Estimate individual asset sensitivity to the USD exchange rate
    usd_beta = REGBETA(res_ret, usd_change, 126)
    
    # 12. Create the macro-tilted factor by scaling stock currency sensitivity by the current regime
    macro_tilt = usd_beta.mul(macro_regime, axis=0)
    
    # 13. Blend components: positive Amihud score, negative friction penalty, and currency tilt
    blended_factor = RANK(amihud_score) - 0.5 * RANK(friction_penalty) + RANK(macro_tilt)
    
    # 14. Apply an agile 50-bar DECAYLINEAR filter to suppress short-term turnover and protect RankICIR
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 50)
    
    return RANK(smoothed_ranks)