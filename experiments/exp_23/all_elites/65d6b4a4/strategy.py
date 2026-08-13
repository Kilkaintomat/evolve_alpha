from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Isolate idiosyncratic trend using a 60d beta window
    # Residualization ensures the factor captures stock-specific strength rather than beta exposure
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom = DECAYLINEAR(resid_ret, 30) + 0.5 * DECAYLINEAR(resid_ret, 60)

    # 2. Risk Normalization: Parkinson volatility range to penalize high-drawdown dispersion
    # Range-based volatility is more robust to intraday noise than return std
    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(20).mean()
    vol_dampener = 1.0 / (parkinson + 1e-6)

    # 3. Volume Conviction: Scale by relative volume to weight high-participation moves
    # Identifying abnormal volume helps filter noise-driven price moves
    avg_vol = TS_MEAN(v, 20)
    rel_vol = v / (avg_vol + 1e-6)
    
    # 4. Signal Ensemble: Combine idiosyncratic momentum with conviction and risk-weights
    # ZSCORE prevents domain dominance and ensures cross-sectional comparability
    raw_signal = ZSCORE(mom) * ZSCORE(rel_vol) * ZSCORE(vol_dampener)

    # 5. Final RANKing for consistent cross-sectional tail behavior
    # RANK ensures we focus on relative performance and satisfy the long-only book harness
    return RANK(raw_signal)