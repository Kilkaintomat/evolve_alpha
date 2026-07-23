from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, DECAYLINEAR, SHIFT, TS_MEAN, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, vwap, value, and turnover fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    value = panel["value"].unstack("secid")
    
    # 2. Scale-invariant overnight gap using differences of logs
    # Prevents low-price scaling instabilities while capturing overnight order-flow imbalances
    prev_close = SHIFT(close, 1)
    overnight_gap = LOG(open_p) - LOG(prev_close)
    
    # 3. Calculate intraday institutional flow pressure
    # Deviation of close from VWAP indicates structural buy/sell imbalances during the day
    vwap_pressure = LOG(close) - LOG(vwap.replace(0, np.nan))
    
    # 4. Integrate trailing value turnover surge to isolate high-conviction institutional volumes
    # A 5-day over 63-day average of value turnover acts as an institutional commitment filter
    value_surge = TS_MEAN(value, 5) / TS_MEAN(value, 63).replace(0, np.nan)
    
    # 5. Combine overnight and intraday pressure signatures into a raw liquidity flow signal
    # We utilize Z-scores to align the different price-volume components into a single metric space
    combined_raw_flow = ZSCORE(overnight_gap) + ZSCORE(vwap_pressure * value_surge)
    
    # 6. Apply trailing noise reduction to the RAW signal prior to cross-sectional ranking
    # This maintains clean time-series properties and avoids the distortion of ranking-based smoothing
    # Combining a medium-term EMA (21) and a long-term DECAYLINEAR (63) creates a robust multi-horizon trend
    smooth_raw_flow = EMA(combined_raw_flow, 21) + DECAYLINEAR(combined_raw_flow, 63)
    
    # 7. Normalize the smooth flow by a medium-term price volatility rank
    # Reduces active weights in high-volatility speculative environments to manage extreme drawdowns
    vol_rank = RANK(TS_STD(close.pct_change(), 63))
    risk_adjusted_flow = smooth_raw_flow / vol_rank.replace(0, np.nan)
    
    # 8. Compute final cross-sectional ranking to generate the long-active ranking engine
    # Slow rankings survive RUONIA + 2% carry costs easily
    final_signal = RANK(risk_adjusted_flow)
    
    return final_signal