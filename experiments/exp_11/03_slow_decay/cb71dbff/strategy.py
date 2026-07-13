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
    # 1. Unstack essential price, volume, value, and market returns fields
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Extract macro time series indicators in wide-form DataFrames to prevent index mismatches
    raw_usd = panel["usdrub"].unstack("secid")
    raw_brent = panel["brent"].unstack("secid")
    
    # 3. Compute Parkinson high-low range volatility as a baseline measure of daily noise (63-bar window)
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 63)
    norm_vol = ZSCORE(RANK(rolling_vol))
    
    # 4. Decompose overnight gap and intraday components for volatility-conditioned reversal
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)
    gap_reversal_spread = ZSCORE(RANK(overnight_ret)) - ZSCORE(RANK(intraday_ret))
    conditioned_reversal = gap_reversal_spread * (norm_vol + 1.5)
    
    # 5. Volatility-and-Volume-conditioned Price Pressure (VWAP Pressure)
    # Measuresclose deviation from VWAP, capturing intraday institutional execution pressure
    vwap_pressure = (adj_close - vwap) / (vwap + 1e-8)
    smooth_vwap_pressure = TS_MEAN(vwap_pressure, 20)
    
    # 6. Signed Amihud Illiquidity / Volume-Price interplay
    # Measures the price impact per unit of volume, signed by return direction, smoothed over 63 bars
    signed_amihud = SIGN(ret) * (ret.abs() / (value + 1e-5))
    amihud_impact = TS_MEAN(signed_amihud, 63)
    
    # 7. Isolate idiosyncratic returns using 75-bar rolling beta
    beta = REGBETA(ret, mkt_ret, 75)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 8. Compute smooth trends for macro variables globally
    usd_smooth = EMA(raw_usd, 10)
    brent_smooth = EMA(raw_brent, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # Normalize macro changes using rolling time-series operators
    usd_norm = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_norm = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    macro_regime = usd_norm - brent_norm
    
    # 9. Estimate asset macro-sensitivities stably using TS_CORR instead of REGBETA
    # TS_CORR provides robust normalized correlation bounds instead of unstable beta magnitudes
    usd_corr = TS_CORR(res_ret, usd_change, 126)
    brent_corr = TS_CORR(res_ret, brent_change, 126)
    macro_tilt = (usd_corr - brent_corr) * macro_regime
    
    # 10. Lead-Lag Cross-Sectional Relationship (New Mechanism)
    # Measures stock sensitivity to lagged market returns (lead-lag effect)
    lagged_mkt_ret = mkt_ret.shift(1)
    lagged_mkt_corr = TS_CORR(ret, lagged_mkt_ret, 63)
    # Multiply by current market return to orient the signal dynamically
    lead_lag_signal = lagged_mkt_corr * mkt_ret
    
    # 11. Blend orthogonal components dynamically using cross-sectional Z-scores
    norm_reversal = ZSCORE(RANK(conditioned_reversal))
    norm_amihud = ZSCORE(RANK(amihud_impact))
    norm_vwap = ZSCORE(RANK(smooth_vwap_pressure))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_lead_lag = ZSCORE(RANK(lead_lag_signal))
    
    blended_factor = (
        0.5 * norm_reversal +
        0.4 * norm_amihud +
        0.3 * norm_vwap +
        0.4 * norm_macro +
        0.3 * norm_lead_lag
    )
    
    # 12. Apply a slow 80-bar linear decay filter to minimize the turnover penalty and protect RankICIR
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 80)
    
    return RANK(smoothed_ranks)