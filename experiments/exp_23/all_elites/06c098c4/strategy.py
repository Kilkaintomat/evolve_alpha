from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range volatility skew capturing regime stress
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)
    vol_skew = parkinson / (DECAYLINEAR(parkinson, 20) + 1e-6)
    
    # 3. Residual Momentum: Idiosyncratic component with a 252-bar window for persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Macro-Regime Filter: Idiosyncratic FX-beta sensitivity to USDRUB
    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
    fx_beta = REGBETA(ret, fx_ret, 60)
    regime_adj = 1.0 / (1.0 + fx_beta.abs())

    # 5. Liquidity Shock: Ratio of short/long term Amihud to identify sudden liquidity drain
    amihud = (ret.abs() / (val + 1e-6))
    liq_score = 1.0 / (1.0 + (amihud.rolling(5).median() / (amihud.rolling(60).median() + 1e-6)))

    # 6. Integrate signals: momentum, microstructure, and regime adjustments
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj * vol_skew
    
    # 7. Final Normalization: Apply smooth liquidity score and ZSCORE
    scaled_signal = (raw_signal * liq_score) / (np.sqrt(vol_proxy) + 1e-6)
    
    return ZSCORE(scaled_signal)