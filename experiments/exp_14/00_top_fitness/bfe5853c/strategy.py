from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, LOG, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, log/adjusted price, and turnover fields
    open_p = panel["open"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Compute a Parkinson-style intraday volatility proxy over a 42-day window
    # High/Low ratio captures intraday range dynamics rather than simple daily closes
    hl_ratio = LOG(high / low.replace(0, np.nan))
    parkinson_vol = TS_MEAN(hl_ratio * hl_ratio, 42).replace(0, np.nan)
    
    # 3. Compute scale-invariant overnight gap and intraday trend path
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 4. Compute medium-term trend sign from split-adjusted closes to filter direction
    # Uses 42 days to coordinate with our volatility scale
    trend_sign = SIGN(DECAYLINEAR(DELTA(adj_close, 42), 15))
    
    # 5. Compute volume surge (short-term 5-day over medium-term 63-day baseline)
    # Normalizes scale disparities across different securities
    vol_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 6. Condition the pressure: multiply price gaps by trend sign and scale by range volatility
    # This penalizes panic-selling gaps while rewarding quiet trend-conforming breakouts
    scaled_gap = ZSCORE(overnight_gap / parkinson_vol)
    conditioned_gap = scaled_gap * trend_sign
    
    # 7. Integrate the volume-conditioned flow component
    flow_signal = ZSCORE(conditioned_gap * vol_surge)
    
    # 8. Apply a robust 60-day DECAYLINEAR smoothing filter directly on the raw signal
    # A long smoothing window isolates low-frequency alpha and dramatically reduces turnover costs
    smoothed_signal = DECAYLINEAR(flow_signal, 60)
    
    # 9. Return the final cross-sectional rank of our slow, smooth signal
    return RANK(smoothed_signal)