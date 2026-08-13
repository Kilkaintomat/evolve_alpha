from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_STD, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive data for microstructure and flow features
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Gap Alpha: capture intraday reversion/follow-through dynamics
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    
    # 2. Volume-Price Interplay: capture flow conviction using abnormal volume and price correlation
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = (vol - avg_vol) / (TS_STD(vol, 60) + 1e-9)
    vol_p_corr = CORR(RANK(ret), RANK(vol), 20)
    flow_alpha = vol_p_corr * abnormal_vol
    
    # 3. Integrate micro-anomalies into a unified intermediate factor
    # Combining flow conviction with gap-based intraday momentum
    raw_alpha = gap + flow_alpha
    
    # 4. Long-horizon persistence and turnover reduction
    # Increasing decay window to 120 days effectively dampens high-frequency churn
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # 5. Cross-sectional normalization and ranking
    # Normalizing at the final stage preserves the information structure of the synthesized signal
    final_alpha = ZSCORE(smoothed_alpha)
    
    return RANK(final_alpha)