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
    SIGN
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack essential price, volume, value, and market returns fields
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Decompose overnight gap and intraday components
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)
    gap_reversal_spread = ZSCORE(RANK(overnight_ret)) - ZSCORE(RANK(intraday_ret))
    
    # 3. Robustly align macro variables across the wider panel to prevent dimensional mismatches
    raw_usd = panel["usdrub"].unstack("secid")
    raw_brent = panel["brent"].unstack("secid")
    
    # 4. Compute Parkinson high-low range volatility as a baseline measure of daily noise
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 63)
    
    # 5. Volatility-conditioned reversal spread (amplified in high volatility, suppressed in calm)
    norm_vol = ZSCORE(RANK(rolling_vol))
    conditioned_reversal = gap_reversal_spread * (norm_vol + 1.5)

    # 6. Estimate market beta with a robust 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 7. IDIOSYNCRATIC BREAKOUT CHANNEL: Combine idiosyncratic trend quality with Amihud illiquidity
    res_std = TS_STD(res_ret, 63) + 1e-5
    std_res_ret = res_ret / res_std
    res_price_path = TS_MEAN(std_res_ret, 63) * 63
    
    # Safe Amihud Illiquidity: absolute returns scaled by volume value
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    
    # Combine price path and illiquidity using ranks to avoid outlier distortion from raw factors
    breakout_signal = RANK(res_price_path) * RANK(amihud_factor)
    
    # 8. Compute smooth trends for macro variables globally across the wide DataFrame
    usd_smooth = EMA(raw_usd, 10)
    brent_smooth = EMA(raw_brent, 10)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # 9. Normalize macro changes using rolling time-series operators
    usd_norm = (usd_change - TS_MEAN(usd_change, 126)) / (TS_STD(usd_change, 126) + 1e-8)
    brent_norm = (brent_change - TS_MEAN(brent_change, 126)) / (TS_STD(brent_change, 126) + 1e-8)
    
    # Dual macro regime: active Brent vs USD/RUB cycle
    macro_regime = usd_norm - brent_norm
    
    # 10. Estimate asset sensitivity to the exchange rate and commodity changes
    usd_beta = REGBETA(res_ret, usd_change, 126)
    brent_beta = REGBETA(res_ret, brent_change, 126)
    
    # Create the dual-macro alignment factor
    macro_tilt = (usd_beta - brent_beta) * macro_regime
    
    # 11. Blend orthogonal components dynamically using cross-sectional Z-scores
    norm_breakout = ZSCORE(RANK(breakout_signal))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_spread = ZSCORE(RANK(conditioned_reversal))
    norm_friction = ZSCORE(RANK(rolling_vol))
    
    # Balanced multi-asset pricing signal
    blended_factor = norm_breakout + norm_macro + 0.5 * norm_spread - 0.2 * norm_friction
    
    # 12. Apply a slower 78-bar linear decay filter to minimize the turnover penalty and protect RankICIR
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 78)
    
    return RANK(smoothed_ranks)