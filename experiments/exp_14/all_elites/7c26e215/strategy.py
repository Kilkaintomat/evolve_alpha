from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT, LOG, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, vwap, value, and adjusted close fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # 2. Scale-invariant overnight gap using LOG difference
    # Captured to measure the non-trading hours sentiment shift
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p / prev_close.replace(0, np.nan))
    
    # 3. Calculate intraday institutional trade pressure (close vs vwap)
    # Captures where the stock closes relative to its daily volume average price
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Integrate intraday range relative position scaled by medium-term volatility regimes (63 days)
    # Normalizes price action range to prevent high-beta stocks from dominating
    vol_ref = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Compute a robust ruble-denominated volume surge modifier (5-day over 63-day baseline)
    # Isolates recent abnormal turnover expansions from baseline liquidity signatures
    val_surge = TS_MEAN(val, 5) / TS_MEAN(val, 63).replace(0, np.nan)
    
    # 6. Apply ZSCORE to each component cross-sectionally before multiplication and addition
    # Keeps all metrics on the same scale and prevents outliers from dominating the signal
    z_overnight = ZSCORE(overnight_gap)
    z_intraday = ZSCORE(intraday_range_pos)
    z_vwap = ZSCORE(vwap_pressure)
    z_surge = ZSCORE(val_surge)
    
    # 7. Synthesize price pressure and volume-conditioned flow
    # Volume-conditioned flow ensures that VWAP deviation is backed by capital flow surge
    price_pressure = z_overnight + z_intraday
    volume_conditioned_flow = ZSCORE(z_vwap * z_surge)
    combined_raw_pressure = price_pressure + volume_conditioned_flow
    
    # 8. Apply a slow 63-day EMA smoothing filter directly on the raw combined signal
    # Slashes annualized turnover, protecting the factor against the T+2 fill friction
    smoothed_raw_signal = EMA(combined_raw_pressure, 63)
    
    # 9. Compute the final cross-sectional RANK to isolate our high-conviction holdings
    final_rank = RANK(smoothed_raw_signal)
    
    return final_rank