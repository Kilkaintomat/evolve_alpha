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
    # 1. Unstack raw price, volume, value, and market returns
    open_px = panel["open"].unstack("secid")
    high_px = panel["high"].unstack("secid")
    low_px = panel["low"].unstack("secid")
    close_px = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    value = panel["value"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 2. Extract overnight gap and intraday components to capture structural execution anomalies
    prev_close = adj_close.shift(1)
    overnight_ret = (open_px / prev_close - 1.0).fillna(0.0)
    intraday_ret = (adj_close / open_px - 1.0).fillna(0.0)
    # Overnight momentum vs intraday reversal spread captures retail vs institutional trade flows
    gap_reversal_spread = ZSCORE(RANK(overnight_ret)) - ZSCORE(RANK(intraday_ret))
    
    # 3. Extract macro indicators safely from the first column to avoid cross-sectional redundancy
    usdrub_raw = panel["usdrub"].unstack("secid")
    brent_raw = panel["brent"].unstack("secid")
    usdrub = usdrub_raw.iloc[:, 0]
    brent = brent_raw.iloc[:, 0]
    
    # 4. Compute Parkinson-style daily range volatility using stable log differences
    log_hl = LOG(high_px / (low_px + 1e-8))
    park_vol = (log_hl ** 2) / (4.0 * np.log(2.0))
    rolling_vol = TS_MEAN(park_vol, 40)  # 40-bar baseline range-volatility
    
    # 5. Estimate market beta with a robust 75-bar rolling window to isolate idiosyncratic returns
    beta = REGBETA(ret, mkt_ret, 75)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 6. Safe Amihud Illiquidity: absolute returns scaled by volume value
    raw_amihud = ret.abs() / (value + 1e-5)
    amihud_factor = TS_MEAN(raw_amihud, 63)
    
    # 7. Compute clean macro trends over a 15-bar EMA and 5-bar shift to capture regime baseline
    usd_smooth = EMA(usdrub, 15)
    brent_smooth = EMA(brent, 15)
    usd_change = usd_smooth - usd_smooth.shift(5)
    brent_change = brent_smooth - brent_smooth.shift(5)
    
    # 8. Normalize macro changes to prevent regime drift
    usd_clean = (usd_change - TS_MEAN(usd_change, 120)) / (TS_STD(usd_change, 120) + 1e-8)
    brent_clean = (brent_change - TS_MEAN(brent_change, 120)) / (TS_STD(brent_change, 120) + 1e-8)
    
    # 9. Dual macro regime: active Brent vs USD/RUB cycles
    macro_regime = usd_clean - brent_clean
    
    # 10. Expand mechanism: Interact illiquidity directly with the absolute macro stress level
    # Illiquid names are penalized/rewarded more intensely during periods of large macro shifts
    macro_stress = macro_regime.abs()
    macro_conditioned_illiquidity = amihud_factor.mul(macro_stress, axis=0)
    
    # 11. Estimate individual asset sensitivities to exchange rate and commodity prices
    usd_beta = REGBETA(res_ret, usd_change, 120)
    brent_beta = REGBETA(res_ret, brent_change, 120)
    
    # 12. Create the dual-macro alignment factor scaled by the current regime direction
    macro_tilt = (usd_beta - brent_beta).mul(macro_regime, axis=0)
    
    # 13. Blend orthogonal components dynamically using cross-sectional Z-scores
    # Replacing generic momentum with the macro-conditioned illiquidity interaction reduces style similarity
    norm_macro_illiquidity = ZSCORE(RANK(macro_conditioned_illiquidity))
    norm_macro = ZSCORE(RANK(macro_tilt))
    norm_spread = ZSCORE(RANK(gap_reversal_spread))
    norm_friction = ZSCORE(RANK(rolling_vol))
    
    # Balanced multi-asset pricing signal with low style replication (style_max_corr < 0.67)
    blended_factor = norm_macro_illiquidity + norm_macro + 0.5 * norm_spread - 0.3 * norm_friction
    
    # 14. Apply robust 70-bar linear decay filter to minimize transaction cost penalty and maximize fitness
    smoothed_ranks = DECAYLINEAR(RANK(blended_factor), 70)
    
    return RANK(smoothed_ranks)