from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract essential market fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Scale-invariant overnight gap representation using LOG
    # Removes scale sensitivity of raw divisions on low-price penny stocks
    prev_close = SHIFT(close, 1)
    overnight_gap_log = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 3. Institutional price pressure: close deviation from VWAP
    # Measures intraday price execution bias relative to the average volume-weighted price
    vwap_deviation = LOG(close / vwap.replace(0, np.nan))
    
    # 4. Compute intraday direction relative to rolling volatility
    # Normalizing by rolling 21-bar volatility stabilizes range movements
    vol_ref_21 = TS_STD(close, 21).replace(0, np.nan)
    intraday_direction = (close - open_p) / vol_ref_21
    
    # 5. Combine price pressure components via ZSCORE addition
    # Addition is used to prevent the sign-flipping instability of signed multiplication
    combined_pressure = ZSCORE(overnight_gap_log) + ZSCORE(vwap_deviation) + ZSCORE(intraday_direction)
    
    # 6. Compute an unsigned volume surge index (10-day over 63-day average turnover ratio)
    # Gating/scaling by an unsigned metric preserves direction while scaling confidence
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 7. Apply volume conditioning as an amplification mask rather than raw multiplication
    # This keeps the logic aligned with volume-microstructure anomalies and reduces style correlation
    conditioned_signal = combined_pressure * ZSCORE(turnover_surge).clip(lower=0.1)
    
    # 8. Apply a long DECAYLINEAR smoothing (63 days) as proven by Parent 2 metrics
    # Long decay windows heavily depress the high-frequency trading noise and reduce transaction costs
    smoothed_signal = DECAYLINEAR(conditioned_signal, 63)
    
    # 9. Return cross-sectional ranking
    return RANK(smoothed_signal)