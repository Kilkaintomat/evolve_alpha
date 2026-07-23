from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, vwap, and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Compute scale-invariant overnight gap using the LOG difference
    # Prevents extreme spikes or division-by-zero on low-priced names
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 3. Calculate intraday institutional trade pressure (close vs vwap)
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Integrate intraday range relative position scaled by a robust standard deviation
    # Adjusted to a 63-day window to capture stable medium-term volatility regimes
    vol_ref = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Compute a 5-day over 63-day volume surge modifier 
    # Isolates recent abnormal turnover expansions from baseline liquidity signatures
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 6. Synthesize the three pressure components
    # We multiply the vwap flow by the turnover surge to condition institutional pressure on volume conviction
    price_pressure = ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    volume_conditioned_flow = ZSCORE(vwap_pressure * turnover_surge)
    combined_raw_pressure = price_pressure + volume_conditioned_flow
    
    # 7. Apply a slow smoothing filter (EMA 42) directly on the RAW combined signal
    # This matches the 'turnover_reduction' insight: smoothing raw values prior to RANK() preserves monotonic relationships
    smoothed_raw_signal = EMA(combined_raw_pressure, 42)
    
    # 8. Compute the final cross-sectional RANK to isolate our high-conviction tail holdings
    final_rank = RANK(smoothed_raw_signal)
    
    return final_rank