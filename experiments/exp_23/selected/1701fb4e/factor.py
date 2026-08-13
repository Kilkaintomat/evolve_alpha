from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN, TS_MAX, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Market-Neutralized Return: Isolate idiosyncratic component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Macro-Conditioning: Interaction with FX trend to adapt to regime shifts
    # Measures how assets align with FX moves; helps reduce style correlation
    fx_corr = CORR(resid_ret, fx, 40)
    
    # 3. Momentum: Use multi-scale decays for smoother signals
    # Replacing binary rolling filters with decay-weighted averages for persistence
    momentum = DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 60)

    # 4. Risk-adjustment: Parkinson volatility to penalize high-dispersion regimes
    # Parkinson vol captures range dispersion more efficiently than return std
    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2)
    vol_dampener = DECAYLINEAR(parkinson, 20)
    
    # 5. Integrated signal: Combine momentum, macro-alignment, and risk-scaling
    # Applying ZSCORE to components before interaction to prevent domain dominance
    signal = ZSCORE(momentum) - 0.5 * ZSCORE(vol_dampener) - 0.3 * ZSCORE(fx_corr)

    # 6. Decay-based Persistence: Replace binary filter with DECAYLINEAR
    # This maintains signal persistence while reducing churn/turnover costs
    final_signal = DECAYLINEAR(signal, 10)

    # 7. Final RANKing for cross-sectional consistency
    return RANK(final_signal)