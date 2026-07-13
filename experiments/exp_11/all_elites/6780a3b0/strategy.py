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
    SHIFT
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack essential price, volume, value, and market returns fields
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Extract macro indicators safely using single-column indexing
    usdrub_raw = panel["usdrub"].unstack("secid")
    brent_raw = panel["brent"].unstack("secid")
    usdrub = usdrub_raw.iloc[:, 0]
    brent = brent_raw.iloc[:, 0]
    
    # 3. Compute Parkinson high-low range volatility as a baseline measure of daily noise
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 63)
    
    # 4. NEW MECHANISM: Cross-sectional lead-lag beta to the lagged market index
    # Measures asset sensitivity to lagged market returns times today's market move
    mkt_ret_lag = SHIFT(mkt_ret, 1)
    lagged_mkt_beta = REGBETA(ret, mkt_ret_lag, 63)
    lead_lag_signal = lagged_mkt_beta.mul(mkt_ret.iloc[:, 0], axis=0)
    
    # 5. Over-night vs Intraday Decomposition normalized by Parkinson range volatility
    # Extracts execution alpha and filters out noise in highly volatile regimes
    overnight_gap = (open_px - SHIFT(close_px, 1)) / (SHIFT(close_px, 1) + 1e-8)
    intraday_range = (close_px - open_px) / (open_px + 1e-8)
    overnight_alpha = TS_MEAN(overnight_gap - intraday_range, 40) / (rolling_vol + 1e-5)
    
    # 6. VWAP Pressure trend to capture short-term supply/demand imbalances
    vwap_pressure = (close_px - vwap) / (vwap + 1e-8)
    vwap_trend = TS_MEAN(vwap_pressure, 40)
    
    # 7. Safe Amihud Illiquidity: absolute returns scaled by volume value
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    
    # 8. Dynamic dual-macro regime tracking (USD & Brent trends)
    usd_smooth = EMA(usdrub, 15)
    brent_smooth = EMA(brent, 15)
    usd_change = usd_smooth - SHIFT(usd_smooth, 5)
    brent_change = brent_smooth - SHIFT(brent_smooth, 5)
    
    usd_norm = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_norm = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    macro_regime = usd_norm - brent_norm
    
    usd_beta = REGBETA(ret, usd_change, 126)
    brent_beta = REGBETA(ret, brent_change, 126)
    macro_tilt = (usd_beta - brent_beta).mul(macro_regime, axis=0)
    
    # 9. Blend orthogonal components dynamically using cross-sectional Z-scores
    norm_lead_lag = ZSCORE(RANK(lead_lag_signal))
    norm_overnight = ZSCORE(RANK(overnight_alpha))
    norm_vwap = ZSCORE(RANK(vwap_trend))
    norm_amihud = ZSCORE(RANK(amihud_factor))
    norm_macro = ZSCORE(RANK(macro_tilt))
    
    # 5-component structural blend to minimize correlation to any single style anchor
    blended_factor = (
        0.20 * norm_lead_lag +
        0.20 * norm_overnight +
        0.20 * norm_vwap +
        0.20 * norm_amihud +
        0.20 * norm_macro
    )
    
    # 10. Apply a slow-tempo 72-bar linear decay filter to minimize turnover and protect RankICIR
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 72)
    
    # 11. Wrap with RANK to ensure a uniform distribution for final portfolio construction
    return RANK(smoothed_ranks)