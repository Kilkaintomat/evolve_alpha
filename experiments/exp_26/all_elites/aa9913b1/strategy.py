from __future__ import annotations
import pandas as pd
from helper import IMAX, EMA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for the cross-section
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Extend recency window to 60 days to reduce turnover and focus on persistent trends
    # IMAX 60 captures the 'new high' anomaly over a longer horizon
    recency = IMAX(h, 60) / 60.0
    
    # 2. Refine volume anomaly with longer smoothing (90 days) to confirm conviction
    # Longer windows filter out transient liquidity shocks that don't represent structural alpha
    avg_vol = EMA(v, 90)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 3. Path quality: distance to rolling 252-bar high
    # This penalizes names in deep drawdowns, ensuring quality-checked alpha
    rolling_max = h.rolling(252).max()
    path_quality = c / (rolling_max + 1e-9)

    # 4. Apply decay-linear weighting to the path quality component
    # This reduces the influence of older price levels in the quality metric
    weighted_path_quality = DECAYLINEAR(path_quality, 60)

    # 5. Composite signal: liquidity-confirmed, quality-checked anomaly
    # Multiplicative interaction enforces that all conditions must act together
    factor = recency * abnormal_vol * weighted_path_quality

    # Final cross-sectional normalization provides stable relative sizing
    return ZSCORE(factor)