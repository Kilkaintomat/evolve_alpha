from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_STD, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Data extraction: Core prices and volume for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid') # Turnover ratio (volume/shares outstanding) captures institutional flows
    vwap = panel['vwap'].unstack('secid')
    cp = c.shift(1)

    # 2. Microstructure: Normalized overnight gap to measure information diffusion 
    gap = (o / (cp + 1e-9)) - 1.0
    norm_gap = ZSCORE(gap)

    # 3. Liquidity: Amihud-style pressure (price-VWAP divergence scaled by turnover)
    # This signals transient liquidity imbalances that institutions leave behind 
    price_pressure = (c / (vwap + 1e-9)) - 1.0
    # Abnormal volume: Cap at 5.0 to mitigate noise from extreme liquidity shocks 
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
    
    # 4. Fusion: Combine features with weighted intensity 
    # We utilize ZSCORE for each component to maintain orthogonality before fusion 
    alpha_raw = ZSCORE(norm_gap) + 0.8 * ZSCORE(price_pressure) + 0.5 * ZSCORE(abnormal_vol)

    # 5. Smoothing: Adjust EMA window to be responsive rather than lagging 
    # A 25-bar EMA allows the signal to capture short-term alpha decay 
    # without triggering excessive rank churn in the long-only book
    smoothed_alpha = EMA(alpha_raw, 25)

    # 6. Final cross-sectional ranking
    # RANK ensures robustness and constrains the impact of single-stock outliers
    return RANK(smoothed_alpha)