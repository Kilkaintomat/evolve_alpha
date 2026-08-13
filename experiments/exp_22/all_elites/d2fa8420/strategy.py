from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data to facilitate cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-conditioning: Continuous FX trend signal
    # Use tanh to map FX trend to a [-1, 1] regime, avoiding binary jumps.
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0) 

    # 2. Structural trend: Capture long-term momentum (252-day slope)
    # Extends info horizon beyond 60 days to stabilize signal over long periods.
    long_term_trend = SLOPE_T(c, 252)
    
    # 3. Microstructure: Parkinson Range to proxy liquidity-related volatility
    # More robust than standard deviation to capture liquidity stress.
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(parkinson_vol, 60) + 1e-9)

    # 4. Conviction: Relative volume as a proxy for high-conviction participation
    rel_vol = v / (TS_MEAN(v, 60) + 1e-9)

    # 5. Composite signal: Combine structural momentum, macro-regime, and volatility scaling
    # Factor scores are multiplied to capture interaction between regimes and trends.
    # The composition is ranked at the final step to ensure cross-sectional robustness.
    alpha_raw = long_term_trend * macro_regime * rel_vol * vol_scaler

    # Final cross-sectional ranking to standardize the signal output
    return RANK(alpha_raw)