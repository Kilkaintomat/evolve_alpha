from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate median volume for relative volume normalization
    # Using rolling 60-bar window to capture baseline liquidity
    med_vol = vol.rolling(60).median()
    rel_vol = vol / med_vol.replace(0, 1e-6)
    
    # Microstructure signal: VWAP-to-Close ratio as a proxy for institutional pressure
    # A divergence indicates potential institutional accumulation (v > c) or distribution (v < c)
    raw_pressure = (v / c) - 1.0
    
    # Weight the pressure by relative volume to amplify signals where liquidity is significant
    # This mechanism helps filter out noise-driven price deviations in thin markets
    weighted_signal = raw_pressure * rel_vol
    
    # Apply EMA(40) smoothing to stabilize ranks and reduce turnover
    # A 40-bar window is chosen to better match the information horizon of liquidity-based anomalies
    smoothed_signal = EMA(weighted_signal, 40)
    
    # Return ZSCORE to provide a stable, cross-sectional ranking
    # ZSCORE handles cross-sectional scaling and maintains the directional information
    return ZSCORE(smoothed_signal)