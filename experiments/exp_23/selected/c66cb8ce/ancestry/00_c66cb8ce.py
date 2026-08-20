from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Use a 252-bar window to enforce long-term persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. FX-Risk sensitivity: Calculate beta of returns to FX changes
    # This captures differential sensitivity to macro-regime shifts per security
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_beta = REGBETA(ret, fx_ret, 60)
    regime_adj = 1.0 / (1.0 + fx_beta.abs().rolling(60).mean())

    # 3. Microstructure: VWAP divergence as a secondary signal
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 4. Integrate momentum and microstructure
    # Using momentum as the primary driver, adjusted by idiosyncratic FX-beta
    raw_signal = (momentum - 0.1 * vwap_divergence) * regime_adj
    
    # 5. Liquidity Filter: Use sigmoid-based continuous weighting instead of hard binary
    # Amihud (ret.abs/val) acts as a penalty for illiquidity
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + np.exp(10 * (RANK(amihud) - 0.8)))
    
    # 6. Final normalization and cross-sectional transformation
    final_signal = raw_signal * liquidity_weight
    return ZSCORE(final_signal)