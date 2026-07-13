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
    # 1. Unstack essential price, volume, value, and dividend fields
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    open_px = panel["open"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # Mask representing active assets on each bar to prevent cross-sectional signaling on dead names
    active_mask = close_px.notna()
    
    # 2. Extract macro indicators safely using cross-sectional mean (exogenous series)
    # Taking the mean across columns extracts the single unified index time-series
    usdrub = panel["usdrub"].unstack("secid").mean(axis=1)
    brent = panel["brent"].unstack("secid").mean(axis=1)
    
    # 3. Estimate market beta with a 63-bar rolling window to isolate idiosyncratic returns
    # Shifting beta prevents look-ahead bias on contemporaneous market moves
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 4. Volatility estimation: Parkinson high-low range volatility
    # This measures the daily price dispersion which underpins liquidity/reversal regimes
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 63)
    
    # 5. Microstructure Reversal: Overnight gap vs Intraday return spread
    # Captures structural execution imbalances between market open and close
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)
    gap_reversal_spread = ZSCORE(RANK(overnight_ret)) - ZSCORE(RANK(intraday_ret))
    
    # Condition overnight reversal on rolling volatility: amplify during high-dispersion regimes
    vol_cond_reversal = gap_reversal_spread * ZSCORE(RANK(rolling_vol))
    
    # 6. Compute smooth macro trends over a 15-bar EMA and 5-bar shift (DELTA)
    usd_change = DELTA(EMA(usdrub, 15), 5)
    brent_change = DELTA(EMA(brent, 15), 5)
    
    # 7. Normalize macro changes over rolling window to prevent regime drift without look-ahead
    usd_clean = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # Define petroruble regime (positive when USD rises and Brent falls)
    macro_regime = usd_clean - brent_clean
    
    # 8. Estimate individual asset sensitivity to macro changes (63-bar window for faster adaptation)
    usd_beta = REGBETA(res_ret, usd_change, 63)
    brent_beta = REGBETA(res_ret, brent_change, 63)
    joint_macro_beta = usd_beta - brent_beta
    
    # Create the macro-tilted factor by safely scaling stock currency sensitivity by the current regime
    macro_tilt = joint_macro_beta.mul(macro_regime, axis=0)
    
    # 9. Liquidity Normalization: Amihud Illiquidity with scaled ruble volume
    # Dividing daily value by its rolling 63-bar mean stabilizes the cross-sectional ranking across market regimes
    norm_value = value / (TS_MEAN(value, 63) + 1e-5)
    normalized_amihud = TS_MEAN(ret.abs() / (norm_value + 1e-5), 63)
    
    # Use medium-term residual return sign to determine flow direction without standard momentum cloning
    res_trend_sign = SIGN(TS_MEAN(res_ret, 40))
    signed_amihud = res_trend_sign * normalized_amihud
    
    # 10. Extract dividend yield carry channel (slow, highly robust structural carry)
    # Filling NaNs with 0 ensures assets without dividends are ranked neutrally
    div_yield = panel["div_yield"].unstack("secid")
    div_yield_clean = div_yield.fillna(0.0).where(active_mask)
    
    # 11. Normalize signals and blend components using static weights to avoid rank-volatility dilution
    norm_reversal = ZSCORE(RANK(vol_cond_reversal)).fillna(0.0).where(active_mask)
    norm_macro = ZSCORE(RANK(macro_tilt)).fillna(0.0).where(active_mask)
    norm_amihud = ZSCORE(RANK(signed_amihud)).fillna(0.0).where(active_mask)
    norm_div = ZSCORE(RANK(div_yield_clean)).fillna(0.0).where(active_mask)
    
    # Balanced multi-pricing signal with lowered style correlation
    blended_factor = (
        0.30 * norm_reversal +
        0.25 * norm_macro +
        0.25 * norm_amihud +
        0.20 * norm_div
    )
    
    # 12. Apply optimized 80-bar linear decay filter to dramatically lower turnover the slow-ranking way
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 80)
    
    # 13. Final rank transformation to secure smooth cross-sectional distribution
    return RANK(smoothed_ranks)