from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, TS_RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, high, low, vwap, and volume/value fields
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # 2. Scale-invariant overnight gap (overnight information flow)
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 3. Institutional close-to-VWAP pressure
    # Deviation of close from VWAP shows intraday buyer conviction
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Ruble-denominated value surge proxy
    # Measures relative attention surge while preventing penny-stock dominance
    val_surge = TS_MEAN(val, 5) / TS_MEAN(val, 63).replace(0, np.nan)
    
    # 5. Clean, continuous trend-strength classifier
    # Replaces the noisy binary sign with a robust rolling 20-day rank of adjusted closes
    trend_strength = TS_RANK(adj_close, 20) - 0.5
    
    # 6. Structuring robust scale-aligned interactions
    # Aligning pressure and volume surge variables using Z-scores before multiplying
    volume_flow_accumulation = ZSCORE(vwap_pressure) * ZSCORE(val_surge)
    
    # 7. Apply a late-stage linear decay filter to control trading turnover
    # Smooths time-series noise and guarantees execution stability
    smooth_gap = DECAYLINEAR(overnight_gap, 63)
    smooth_vol_flow = DECAYLINEAR(volume_flow_accumulation * trend_strength, 63)
    
    # 8. Un-correlated compound signal formulation
    # Equal-weighted ZSCORE combination ensures robust distribution across time
    combined_signal = ZSCORE(smooth_gap) + ZSCORE(smooth_vol_flow)
    
    # 9. Return the final cross-sectional rank
    return RANK(combined_signal)