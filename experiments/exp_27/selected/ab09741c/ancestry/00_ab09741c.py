from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Parkinson Volatility for robust scaling
    # Measures dispersion normalized by price range to filter for liquidity
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # 2. Institutional Flow Proxy: Rank-based Return-Volume correlation
    # Captures persistent interest; using RANK prevents outliers from dominating signal
    flow = RANK(CORR(ret, v, 30))

    # 3. Microstructure Gate: VWAP-Price divergence normalized by vol
    # Acts as a proxy for institutional execution pressure
    vwap_pressure = (c - vwap) / (vol_adj + 1e-6)

    # 4. Volume Normalization: ZSCORE of RANK to ensure cross-sectional consistency
    # Replaces noisy relative turnover with stable rank-transformed distribution
    rel_vol = ZSCORE(RANK(turnover).rolling(60).mean())

    # 5. Idiosyncratic component: Beta residual to isolate firm-specific performance
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # 6. Composite Alpha Construction
    # Combine flow, microstructure execution proxies, and residual returns
    # The signal is tilted by flow and filtered by institutional volume participation
    raw_signal = (flow + vwap_pressure + res_norm) * rel_vol
    
    # 7. Temporal Smoothing: 30-bar decay for increased responsiveness
    # Balances signal decay with the turnover regularizer requirements
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional rank for stable beta-neutral projection
    return RANK(smoothed)