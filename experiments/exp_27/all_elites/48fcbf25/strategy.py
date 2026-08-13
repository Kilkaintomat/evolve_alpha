from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core components for microstructure analysis
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Corwin-Schultz proxy: Using daily high-low ratios as a measure of spread friction
    # Spread proxy: (log(H/L))^2 / (4*ln(2)) represents variance, here we capture the range intensity
    spread = (np.log(h / l + 1e-9) ** 2)
    
    # 2. Macro-regime conditioning: Trend of USDRUB over 20 bars
    # Captures regime sensitivity (e.g. flight to quality or currency-driven shifts)
    usdrub_trend = np.sign(usdrub.diff(20))
    
    # 3. Microstructure Anomaly: Spread signal modulated by macro environment
    # Negative relationship: higher spreads (illiquidity) often mean revert in idiosyncratic sense
    raw_signal = -spread * usdrub_trend
    
    # 4. Multi-scale smoothing: Blend short-term (5-bar) and medium-term (60-bar) EMA
    # Forces persistence and reduces churn while maintaining current responsiveness
    smooth_short = EMA(raw_signal, 5)
    smooth_long = EMA(raw_signal, 60)
    combined = 0.6 * smooth_short + 0.4 * smooth_long
    
    # 5. Cross-sectional ranking for beta-neutral projection
    # ZSCORE/RANK ensures stable input for the projection plane (1, beta)
    return ZSCORE(RANK(combined))