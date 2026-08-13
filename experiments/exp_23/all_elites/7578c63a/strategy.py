from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, ZSCORE, TS_MEAN, SIGN, DELTA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized range volatility for signal path stabilization
    # Replaces noisy inverse Parkinson scaling with a standardized range measure
    range_vol = TS_MAX(h, 20) / (TS_MIN(l, 20) + 1e-9)
    v_damp = ZSCORE(range_vol)
    
    # 2. Relative Liquidity Shock: Identify abnormal volume as conviction weight
    # Using a shorter EMA trend to capture immediate liquidity shocks
    adv60 = TS_MEAN(v, 60)
    conviction = v / (adv60 + 1e-9)
    
    # 3. Macro Regime Tilt: Use USDRUB trend to sign the microstructure alpha
    # This reduces correlation to generic styles by forcing regime-specific signal logic
    macro_trend = SIGN(DELTA(usdrub, 20))
    
    # 4. Composite Alpha: Combine microstructure pressure with liquidity conviction
    # Pressure defined as price-range efficiency
    raw_signal = (c / (h + 1e-9)) * conviction * macro_trend
    
    # 5. Smoothing: Increased DECAYLINEAR window to 120 bars to improve turnover penalty
    # This addresses the high autocorrelation and churn observed in parent lineage
    smoothed = DECAYLINEAR(raw_signal, 120)
    
    # 6. Final signal normalization
    # ZSCORE ensures robust cross-sectional ordering and handles out-of-sample noise
    return ZSCORE(smoothed) / (v_damp + 1e-6)