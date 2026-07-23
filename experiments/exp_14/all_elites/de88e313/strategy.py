from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, vwap, and turnover fields into wide format (begin x secid)
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Calculate the intraday VWAP pressure (close-to-VWAP deviation)
    # Positive deviation signals robust institutional intraday buying pressure
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 3. Overnight-gap reaction proxy using VWAP to prevent split/dividend ex-date discrepancies
    # Gap = (Open_t - VWAP_t-1) / VWAP_t-1
    prev_vwap = SHIFT(vwap, 1)
    overnight_gap = (open_p - prev_vwap) / prev_vwap.replace(0, np.nan)
    
    # 4. Intraday range position relative to 63-day medium-term rolling close volatility
    # Normalization with 63-day standard deviation stabilizes regime transitions
    vol_ref = TS_STD(close, 63).replace(0, np.nan)
    intraday_range_pos = (close - open_p) / vol_ref
    
    # 5. Combine the three components into a multi-dimensional flow pressure signal
    total_pressure = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap) + ZSCORE(intraday_range_pos)
    
    # 6. Smooth the raw pressure indicator prior to ranking to preserve structural signal attributes
    # Slower signals survive RUONIA + 2% carry costs easily
    smooth_pressure = EMA(total_pressure, 21)
    
    # 7. Compute medium-term quarterly volatility rank to adjust for risk
    vol_rank = RANK(TS_STD(close.pct_change(), 63))
    risk_adj_pressure = smooth_pressure / vol_rank.replace(0, np.nan)
    
    # 8. Compute the volume surge indicator (5-day over 63-day average turnover ratio)
    # Isolates short-term volume activity from medium-term liquidity baseline
    turnover_surge = TS_MEAN(turnover, 5) / TS_MEAN(turnover, 63).replace(0, np.nan)
    
    # 9. Intersect raw components: scale risk-adjusted pressure by volume surge
    # Limits signal strength to cases with institutional backing (high turnover support)
    conditioned_signal = risk_adj_pressure * turnover_surge
    
    # 10. Apply cross-sectional RANK to format the final continuous alpha factor
    return RANK(conditioned_signal)