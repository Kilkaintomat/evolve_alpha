from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, DELTA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract price, volume, and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    value = panel["value"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # 2. Intraday VWAP pressure (close-to-VWAP deviation)
    # Captures accumulation/distribution price pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Overnight sentiment gap reaction
    prev_close = SHIFT(close, 1)
    overnight_gap = (open_p - prev_close) / prev_close.replace(0, np.nan)
    
    # 4. Range position scaled by volatility to limit extreme daily outliers
    vol_ref_63 = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref_63
    
    # 5. Combine price pressure signals additively to prevent multiplication instability
    # Adding ZSCOREs preserves directional alignment and reduces noise
    combined_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Trend direction (quarterly 63-day window)
    # Using SIGN of DECAYLINEAR trend creates a robust, outlier-resistant regime filter
    trend_strength = DECAYLINEAR(ret, 63) / (TS_STD(ret, 63).replace(0, np.nan) + 1e-5)
    trend_direction = SIGN(trend_strength)
    
    # 7. Turnover surge indicator (10-day over 63-day baseline)
    # Serves as a strictly positive conditioning mask (amplification/dampening)
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 8. Amihud illiquidity momentum to capture liquidity-driven reversals
    amihud = abs(ret) / (value.replace(0, np.nan) + 1e-5)
    amihud_surge = TS_MEAN(amihud, 10) / (TS_MEAN(amihud, 63).replace(0, np.nan) + 1e-8)
    
    # 9. Synthesize flow, liquidity, and trend direction
    # Multiplied only by non-negative multipliers (turnover_surge, amihud_surge) and the trend SIGN regime
    # This entirely avoids sign-flipping chaos while scaling elements under high active volume
    conditioned_signal = (combined_pressure + ZSCORE(amihud_surge)) * trend_direction * (1.0 + turnover_surge)
    
    # 10. Apply decay-weighted smoothing (45 days) to control turnover and optimize the Martin ratio
    # 45 days exploits Parent 2's turnover headroom to capture faster alpha components safely
    smooth_signal = DECAYLINEAR(conditioned_signal, 45)
    
    # 11. Cross-sectional rank output
    return RANK(smooth_signal)