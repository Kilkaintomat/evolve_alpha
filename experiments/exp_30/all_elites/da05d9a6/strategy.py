from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data fields for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate Amihud-style illiquidity proxy (abs return / ruble turnover)
    # This measures price impact per unit of volume, capturing microstructure friction.
    ret = c.pct_change()
    amihud = (ret.abs() / val).replace([float('inf'), -float('inf')], float('nan'))
    
    # Compute price-volume interaction: volume momentum normalized by local price movement.
    # Using a 20-bar window for stability vs the original 9/26/12 windows.
    vol_mom = (TS_MEAN(v, 10) - TS_MEAN(v, 30)) / TS_MEAN(v, 20)
    
    # Interaction: scale the volume signal by the inverse of liquidity to favor
    # volume-driven trends in names where price impact is high.
    signal = vol_mom / (1.0 + TS_MEAN(amihud, 20))
    
    # Apply DECAYLINEAR to the final signal to increase persistence and decrease turnover.
    # This helps mitigate the high-frequency churn penalty.
    smoothed_signal = DECAYLINEAR(signal, 10)
    
    # ZSCORE aligns the factor cross-sectionally for consistency, replacing the
    # arbitrary constant scaling (100) used in the parent.
    return ZSCORE(smoothed_signal)