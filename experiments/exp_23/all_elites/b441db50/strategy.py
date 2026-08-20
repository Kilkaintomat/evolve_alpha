from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_SUM, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core series
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = c.pct_change(fill_method=None)
    bm = panel['imoex'].groupby(level='begin').first()
    
    # 1. Capture microstructure inefficiency via Price/VWAP deviation
    # Deviation from VWAP helps identify stocks trading at local extremes vs volume
    price_vwap_dev = (c / vwap) - 1.0
    
    # 2. Compute benchmark-relative momentum using decay-linear weighting
    # This replaces fixed 20-bar windows with sensitivity to recent trends
    ret_centered = ret - DECAYLINEAR(ret, 20)
    bm_centered = bm - DECAYLINEAR(bm, 20)
    
    # Core alpha: Interaction of price-volume deviation with benchmark-relative return
    # We use DECAYLINEAR for temporal weighting to stabilize the signal against noisy periods
    alpha = DECAYLINEAR(ret_centered.sub(bm_centered ** 2, axis=0), 20)
    combined = alpha * price_vwap_dev
    
    # 3. Apply cross-sectional rank normalization to ensure distribution stability
    # This reduces sensitivity to outliers and helps the long-only book formation
    ranked = RANK(combined)
    
    # 4. Apply EMA smoothing (alpha=0.3) to dampen signal turnover
    # High signal turnover was a major penalty in the parent; this stabilizes the ranking
    return EMA(ranked, 5)