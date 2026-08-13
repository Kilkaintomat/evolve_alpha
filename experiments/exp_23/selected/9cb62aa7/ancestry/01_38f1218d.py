from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price series
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: Volume-weighted VWAP divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    rel_val = val / (val.rolling(60).median() + 1e-3)
    vwap_signal = vwap_div * rel_val

    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Overnight-Intraday Decomposition: capture gap persistence
    gap = (open_p / close.shift(1) - 1.0)
    gap_signal = DECAYLINEAR(gap, 20)

    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
    vol_penalty = ZSCORE(parkinson)

    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
    # Modulated by macro regime and relative volatility penalty
    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
    final_signal = raw_signal - 0.1 * vol_penalty

    # 7. Final cross-sectional normalization
    return RANK(final_signal)