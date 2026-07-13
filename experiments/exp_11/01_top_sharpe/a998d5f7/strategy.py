from __future__ import annotations

import pandas as pd
import numpy as np

from helper import EMA, RANK, REGBETA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR, LOG, SIGN, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, volume, value, and market returns
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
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
    
    # 7. Compute smooth macro trends over a 15-bar EMA and 5-bar shift (DELTA)
    usd_change = DELTA(EMA(usdrub, 15), 5)
    brent_change = DELTA(EMA(brent, 15), 5)
    
    # 8. Corrected: Normalize macro changes over rolling window to prevent regime drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # 9. Define petroruble regime (positive when USD rises and Brent falls)
    macro_regime = usd_clean - brent_clean
    
    # 10. Estimate individual asset sensitivity to the USD and Brent changes (dual-macro exposure)
    usd_beta = REGBETA(res_ret, usd_change, 126)
    brent_beta = REGBETA(res_ret, brent_change, 126)
    joint_macro_beta = usd_beta - brent_beta
    
    # 11. Create the macro-tilted factor by safely scaling stock currency sensitivity by the current regime
    macro_tilt = joint_macro_beta.mul(macro_regime, axis=0)
    
    # 12. Construct signed Amihud Illiquidity factor to capture directional liquidity-driven price impact
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    signed_amihud = SIGN(res_price) * amihud_factor

    # 13. Overnight vs Intraday Decomposition to extract execution alpha (normalized by range volatility)
    overnight_gap = (open_px - close_px.shift(1)) / (close_px.shift(1) + 1e-8)
    intraday_range = (close_px - open_px) / (open_px + 1e-8)
    overnight_alpha = TS_MEAN(overnight_gap - intraday_range, 40) / (rolling_vol + 1e-5)
    
    # 14. Blend components dynamically using cross-sectional rank Z-scores
    # Downweighted path momentum to lower canonical style correlation
    norm_path = ZSCORE(RANK(res_price))
    norm_amihud = ZSCORE(RANK(signed_amihud))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_overnight = ZSCORE(RANK(overnight_alpha))
    
    # 4-component balanced structural alpha model with elevated overnight & macro weights
    blended_factor = (
        0.10 * norm_path + 
        0.25 * norm_amihud + 
        0.35 * norm_macro + 
        0.30 * norm_overnight
    )
    
    # 15. Apply optimized 75-bar linear decay filter to buffer transaction costs and minimize turnover penalty
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 75)
    
    # 16. Wrap the final output back in RANK to fix any distribution smearing caused by DECAYLINEAR
    return RANK(smoothed_ranks)