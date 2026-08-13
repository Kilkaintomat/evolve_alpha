from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Residual Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 3. Adaptive Liquidity Filter: Use Amihud-style impact measure (ret/value) for normalization
    amihud = ret.abs() / (val + 1e-6)
    liq_risk = resid_ret / (amihud.rolling(60).median() + 1e-6)
    
    # 4. Regime Modulation: Use RUONIA rate changes to pick macro-sensitive alpha
    ruonia_trend = ruonia.diff(20)
    macro_factor = 1.0 + RANK(ruonia_trend)

    # 5. Parkinson range normalization for cross-sectional stability
    parkinson = np.log(high / (low + 1e-6))**2
    vol_adj = DECAYLINEAR(parkinson, 20) + 1e-9
    
    # 6. Composite signal: Combine momentum, impact, microstructure, and regime sensitivity
    # Subtract vwap_divergence to provide stylistic diversity
    raw_signal = ((liq_risk - 0.2 * vwap_divergence) * macro_factor) / (vol_adj + 1e-9)

    # 7. Smoothing: Use a 60-bar decay window (reduced from 120) to balance turnover and responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Normalize cross-sectionally for stable ranking input
    return RANK(smoothed_signal)