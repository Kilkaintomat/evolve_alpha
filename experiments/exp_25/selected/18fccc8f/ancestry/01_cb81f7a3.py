from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for the mechanism
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP pressure (close / vwap - 1)
    # Captures intraday price-liquidity mismatch
    vwap_pressure = (c / vwap) - 1.0

    # 2. Asset-specific macro-loading: Regress returns on USDRUB change
    # Captures individual stock beta to FX shocks locally
    fx_diff = usdrub - SHIFT(usdrub, 1)
    fx_beta = REGBETA(ret, fx_diff, 60)

    # Combine the microstructure signal with the macro-beta sensitivity
    # VWAP pressure informs timing, FX-beta informs risk-adjusted regime tilt
    composite = vwap_pressure * fx_beta

    # 3. Apply smoothing to force a lower-churn ranking (target rank_autocorr > 0.9)
    # DECAYLINEAR (60-day) preserves trend direction while reducing signal noise
    smoothed = DECAYLINEAR(composite, 60)

    # 4. Normalize the factor cross-sectionally for robust ranking
    # ZSCORE ensures the factor is stable across varying market volatility
    return ZSCORE(smoothed)