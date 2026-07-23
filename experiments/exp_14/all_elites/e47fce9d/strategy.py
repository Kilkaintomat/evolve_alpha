from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, vwap, and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Compute a scale-invariant overnight gap using the LOG difference of open and previous close
    # This prevents division-by-zero or extreme spikes on low-priced penny stocks
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 3. Calculate institutional close-to-VWAP pressure
    # A positive deviation shows strong intraday institutional buy-side pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Integrate intraday range relative position scaled by a stable rolling standard deviation
    # An active window of 63 days matches the medium-term market regimes
    vol_ref = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Compute a volume surge modifier (5-day vs 63-day average turnover ratio)
    # This isolates recent active volume trends from baseline liquidity signatures
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 6. Combine overnight gap, intraday positioning, and volume-conditioned VWAP flow
    # Summing Z-scores ensures independent, un-correlated signal contributions
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    volume_flow_signal = ZSCORE(vwap_pressure * turnover_surge)
    combined_raw_signal = price_pressure + volume_flow_signal
    
    # 7. Apply a long DECAYLINEAR smoothing (63 days) directly on the RAW combined signal
    # By smoothing raw values instead of ranked outputs, we preserve precise relative metrics
    # This slow smoothing window minimizes trading turnover and transaction costs
    smoothed_raw_signal = DECAYLINEAR(combined_raw_signal, 63)
    
    # 8. Compute the final cross-sectional RANK to isolate our high-conviction tail holdings
    final_rank = RANK(smoothed_raw_signal)
    
    return final_rank