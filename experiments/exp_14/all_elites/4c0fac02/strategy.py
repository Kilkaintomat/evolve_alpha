from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD, TS_MEAN, TS_RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw price, high, low, vwap, and volume/value fields from the panel
    open_p = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    
    # 2. Compute split-adjusted overnight information flow to prevent corporate action distortions
    # We calculate the adjustment factor ratio to correctly align raw open with split-adjusted history
    adj_ratio = adj_close / close.replace(0, np.nan)
    adj_open = open_p * adj_ratio
    prev_adj_close = SHIFT(adj_close, 1)
    overnight_gap = LOG(adj_open / prev_adj_close.replace(0, np.nan))
    
    # 3. Institutional close-to-VWAP pressure indicator
    # A raw deviation of close from intraday volume-weighted average price
    vwap_pressure = close / vwap.replace(0, np.nan) - 1.0
    
    # 4. Ruble-denominated value surge proxy
    # Captured as the ratio of short-term (5-day) to long-term (80-day) liquidity baseline
    val_surge = TS_MEAN(val, 5) / TS_MEAN(val, 80).replace(0, np.nan)
    
    # 5. Volatility-conditioned trend strength classifier
    # We calculate a Parkinson-style daily high-low range to proxy trading path risk
    hl_range = LOG(high / low.replace(0, np.nan))
    hl_vol = TS_MEAN(hl_range, 20).replace(0, np.nan)
    
    # Continuous trend signal weighted inversely by the volatility pattern to reward low-risk trends
    trend_strength = (TS_RANK(adj_close, 20) - 0.5) / hl_vol
    
    # 6. Structured robust scale-aligned volume-flow signature
    # Cross-sectional alignment of vwap pressure and value surge prior to multiplication
    volume_flow_accumulation = ZSCORE(vwap_pressure) * ZSCORE(val_surge)
    
    # 7. Apply a late-stage linear decay filter of 80 days to suppress turnover
    # The slower 80-day window is designed to aggressively lower the turnover penalty below 15%
    smooth_gap = DECAYLINEAR(overnight_gap, 80)
    smooth_vol_flow = DECAYLINEAR(volume_flow_accumulation * trend_strength, 80)
    
    # 8. Combine the two orthogonal channels using cross-sectional ZSCORE addition
    combined_signal = ZSCORE(smooth_gap) + ZSCORE(smooth_vol_flow)
    
    # 9. Return the clean, low-turnover cross-sectional ranking
    return RANK(combined_signal)