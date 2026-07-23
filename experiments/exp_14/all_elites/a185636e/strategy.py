from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, DELTA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract price, volume, and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    value = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # 2. Intraday VWAP pressure (close-to-VWAP log deviation to prevent outlier scaling)
    # Captures intraday distribution/accumulation pricing dynamics
    vwap_pressure = LOG(close) - LOG(vwap.replace(0, np.nan))
    
    # 3. Overnight sentiment gap reaction
    # Uses scale-invariant log differences to make performance consistent across price levels
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p) - LOG(prev_close.replace(0, np.nan))
    
    # 4. Range position scaled by price volatility to limit extreme daily outliers
    vol_ref_63 = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref_63
    
    # 5. Combine price pressure signals additively
    # Sum of ZSCOREs preserves clean cross-sectional shape and prevents variable scale dominance
    combined_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Smooth trend direction (quarterly 63-day window) using continuous ZSCORE scaling
    # This prevents the abrupt signal flips caused by discrete SIGN operators and lowers turnover
    trend_strength = DECAYLINEAR(ret, 63) / (TS_STD(ret, 63).replace(0, np.nan) + 1e-5)
    trend_direction_smooth = ZSCORE(trend_strength)
    
    # 7. Turnover surge indicator (10-day over 63-day baseline) normalized via ZSCORE
    # Restricts outlier stocks from dominating the cross-sectional shape
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63).replace(0, np.nan)
    turnover_surge_norm = ZSCORE(turnover_surge)
    
    # 8. Amihud illiquidity momentum to capture liquidity-driven reversals
    # Normalized cross-sectionally to avoid raw scale issues
    amihud = abs(ret) / (value.replace(0, np.nan) + 1e-5)
    amihud_surge = TS_MEAN(amihud, 10) / (TS_MEAN(amihud, 63).replace(0, np.nan) + 1e-8)
    amihud_surge_norm = ZSCORE(amihud_surge)
    
    # 9. Multiplicatively synthesize flow, liquidity, and trend direction smoothly
    # Adding 2.0 to the standardized surges ensures the scale multiplier remains positive
    liquidity_multiplier = (2.0 + turnover_surge_norm) * (2.0 + amihud_surge_norm)
    conditioned_signal = (combined_pressure + amihud_surge_norm) * trend_direction_smooth * liquidity_multiplier
    
    # 10. Apply decay-weighted smoothing (60 days) to curb annual turnover below 10%
    # 60 days balances the fast signal elements with the transaction cost penalty threshold
    smooth_signal = DECAYLINEAR(conditioned_signal, 60)
    
    # 11. Cross-sectional rank output
    return RANK(smooth_signal)