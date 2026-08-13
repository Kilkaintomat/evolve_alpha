from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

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
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
    # Use rolling 60-day standard deviation to gauge macro-instability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Refined Microstructure: VWAP divergence with relative turnover filter
    # Use relative turnover (val / median) to identify significant price drift
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    rel_val = val / (val.rolling(60).median() + 1e-3)
    vwap_signal = vwap_div * rel_val

    # 3. Residual Momentum: Idiosyncratic component with moderate 120-day decay
    # Removes market beta to focus on unique stock-specific momentum
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Volatility Normalization: Cross-sectional Z-score of Parkinson range
    # Penalize alpha in names with high range-based variance cross-sectionally
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_adj = 1.0 / (ZSCORE(parkinson.rolling(60).mean()) + 5.0)

    # 5. Composite Alpha Construction
    # Combine momentum with microstructure correction, modulated by regime/vol
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj

    # 6. Final cross-sectional ranking
    # RANK ensures we focus on the relative strength of the signal
    return RANK(raw_signal)