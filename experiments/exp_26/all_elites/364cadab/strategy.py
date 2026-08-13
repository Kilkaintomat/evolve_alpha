from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SIGNEDPOWER, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close divergence normalized by adaptive Parkinson range volatility
    # Parkinson range provides a more robust estimate of intraday volatility than high-frequency returns
    log_range = np.log((h / (l + 1e-9)).clip(1.0001, 2.0))
    parkinson_vol = EMA(log_range**2, 20).pow(0.5)
    vwap_pressure = -(c - vw) / (c * (parkinson_vol + 1e-9))

    # 2. Liquidity Conviction: Relative abnormal volume to weight the pressure signal
    # This ensures higher weighting on signals backed by increased trading conviction
    avg_vol = EMA(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)
    
    # 3. Composite Signal Generation
    # Interaction of microstructure pressure and volume conviction
    raw_alpha = vwap_pressure * abnormal_vol
    
    # 4. Non-linear scaling to heighten signal dispersion
    # SIGNEDPOWER amplifies strongest conviction points without flipping ranks
    scaled_alpha = SIGNEDPOWER(raw_alpha, 1.5)
    
    # 5. Final cross-sectional normalization for stable B2 projection
    # RANK ensures uniform distribution across the universe
    return RANK(scaled_alpha)