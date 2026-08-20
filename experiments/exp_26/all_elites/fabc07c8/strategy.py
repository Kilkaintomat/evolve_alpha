from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure analysis
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Amihud-style illiquidity: absolute return divided by volume
    # This captures the price impact of volume, a known source of alpha.
    illiquidity = ret.abs() / (v + 1e-9)
    
    # Normalize relative volume for institutional participation weighting
    # This ensures illiquidity is measured against local volume context.
    avg_vol = TS_MEAN(v, 60)
    rel_vol = v / (avg_vol + 1e-9)
    
    # Construct the base signal: high illiquidity relative to volume indicates
    # microstructure friction and potential reversal opportunities.
    raw_signal = illiquidity * rel_vol
    
    # Use DECAYLINEAR to smooth the illiquidity signal over 20 days.
    # This reduces turnover compared to raw sums and improves signal persistence.
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Final cross-sectional normalization using ZSCORE of RANK
    # This stabilizes the distribution and prevents volatility outliers from
    # dominating the cross-section, which improves the Martin recency/consistency.
    return ZSCORE(RANK(smoothed_signal))