from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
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
    
    # 2. Path-Quality: Parkinson range volatility scaled by 20-day vol-of-vol for regime sensitivity
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_of_vol = TS_STD(parkinson, 20)
    vol_proxy = DECAYLINEAR(parkinson + vol_of_vol, 120)
    
    # 3. Residual Momentum: Idiosyncratic component with 252-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Macro-Regime Filter: Adjust for FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 5. Integrate signals
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Volatility adjustment
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Soft Liquidity Filter: Use rank-based Amihud to dampen turnover instead of binary gate
    amihud = abs(ret) / (val + 1e-6)
    liq_penalty = 1.0 - RANK(amihud.rolling(20).median())
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal * liq_penalty)