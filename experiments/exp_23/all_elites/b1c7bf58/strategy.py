from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with reduced weight to avoid noise injection
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Path-Quality: Parkinson range volatility term structure
    # Comparing short-term (20) and long-term (120) for volatility regime awareness
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_short = TS_MEAN(parkinson, 20)
    vol_long = TS_MEAN(parkinson, 120)
    vol_regime = 1.0 / (1.0 + np.maximum(vol_short / (vol_long + 1e-6) - 1.0, 0.0))
    
    # 3. Residual Momentum: Idiosyncratic component with extended 180-day decay
    # Increased window to enforce persistence and reduce churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Macro-Condition: USDRUB trend to modulate signal strength
    # Adjusting alpha based on macro-regime direction
    macro_tilt = np.sign(usdrub / usdrub.shift(20) - 1.0)

    # 5. Composite Alpha Construction
    # Integrate momentum and microstructure with volatility regime filtering
    raw_signal = (momentum - (0.1 * vwap_divergence)) * vol_regime * macro_tilt
    
    # 6. Quality Filter: Amihud-based liquidity management
    amihud = abs(ret) / (val + 1e-6)
    liq_filter = 1.0 - RANK(amihud)
    final_signal = raw_signal * liq_filter

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)