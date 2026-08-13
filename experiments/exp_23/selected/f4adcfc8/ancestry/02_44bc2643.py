from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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

    # 1. Microstructure: VWAP divergence to capture institutional drift
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility log-squared range
    # Accelerated to 20-bar mean to capture rapid regime shifts in volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = RANK(parkinson.rolling(20).mean())
    
    # 3. Residual Momentum: Use EMA to balance responsiveness and persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Macro-Regime Filter: Adjust for FX volatility
    # Normalizes across macro regimes to dampen signal noise during instability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Amihud-style illiquidity measure
    # Captures microstructure frictions; replaces redundant volume ranks
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-amihud.rolling(20).median())

    # 6. Integrate signal components
    # Composite logic: Momentum + VWAP mean-reversion, scaled by liquidity and macro stability
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 7. Apply liquidity filter and volatility normalization
    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
    
    # 8. Final cross-sectional normalization for a stable ranking
    return ZSCORE(scaled_signal)