from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primary metrics for computation
    # Using vwap as the price reference to capture volume-price divergence
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['imoex'].unstack('secid')
    
    # Compute price-vwap divergence as a proxy for conviction
    # Divergence from VWAP is less correlated with naive momentum
    divergence = (c / vwap) - 1.0
    
    # Apply rank-normalization and Z-score to neutralize outliers
    norm_div = ZSCORE(RANK(divergence.fillna(0)))
    
    # Apply heavy decay smoothing to improve rank-autocorrelation
    # 60-bar decay ensures stable signals and reduces turnover
    smoothed = DECAYLINEAR(norm_div, 60)
    
    # Regime conditioning: scale signal by local market trend
    # This helps in consistent performance across different market regimes
    mkt_trend = (mkt / mkt.shift(60)) - 1.0
    conditioned = smoothed * mkt_trend.fillna(0).clip(-1, 1)
    
    # Return final raw factor for cross-sectional ranking
    return conditioned