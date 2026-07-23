from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, TS_RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw and adjusted price, high, low, vwap, and volume/value fields
    open_p = panel["open"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # 2. Scale-invariant overnight gap using split-adjusted prices
    # Prevents corporate action distortions on the overnight return vector
    prev_adj_close = SHIFT(adj_close, 1)
    prev_close = SHIFT(close, 1)
    # Compute the overnight return path using the adjusted open to adjusted close ratio
    adj_open = open_p * (adj_close / close.replace(0, np.nan))
    overnight_gap = LOG(adj_open / prev_adj_close.replace(0, np.nan))
    
    # 3. Institutional close-to-VWAP pressure
    # Deviation of close from VWAP shows intraday institutional buyer conviction
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Ruble-denominated value surge proxy
    # Measures relative attention surge while preventing penny-stock dominance
    val_surge = TS_MEAN(val, 5) / TS_MEAN(val, 80).replace(0, np.nan)
    
    # 5. Parkinson-style volatility-conditioned trend-strength classifier
    # Estimates stable intraday range volatility over an 80-bar window to adjust raw trends
    range_term = LOG(high / low.replace(0, np.nan)) ** 2
    parkinson_vol = (TS_MEAN(range_term, 80) / (4.0 * np.log(2.0))) ** 0.5
    raw_trend = TS_RANK(adj_close, 20) - 0.5
    trend_strength = raw_trend / parkinson_vol.replace(0, np.nan)
    
    # 6. Structuring robust scale-aligned interactions
    # Aligning pressure and volume surge variables using Z-scores before multiplying
    volume_flow_accumulation = ZSCORE(vwap_pressure) * ZSCORE(val_surge)
    
    # 7. Apply a late-stage linear decay filter of 80 bars to aggressively control trading turnover
    # Smooths time-series noise and guarantees execution stability
    smooth_gap = DECAYLINEAR(overnight_gap, 80)
    smooth_vol_flow = DECAYLINEAR(volume_flow_accumulation * trend_strength, 80)
    
    # 8. Un-correlated compound signal formulation
    # Equal-weighted ZSCORE combination ensures robust distribution across time
    combined_signal = ZSCORE(smooth_gap) + ZSCORE(smooth_vol_flow)
    
    # 9. Return the final cross-sectional rank
    return RANK(combined_signal)