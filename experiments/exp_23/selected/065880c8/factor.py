from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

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

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    # Captures price-volume pressure indicative of institutional accumulation
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with shorter decay (126 days) for responsiveness
    # Shorter window to improve RankICIR and reduce signal lag
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 126)

    # 4. Volatility Normalization: Idiosyncratic volatility penalty
    # Penalize alpha in names with high residual variance to stabilize the book
    res_std = TS_STD(resid_ret, 60)
    ivol_adj = 1.0 / (res_std + 1e-6)

    # 5. Composite Alpha Construction
    # Combined signal with momentum dominance; micro-signal acts as a correction
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * ivol_adj

    # 6. Final cross-sectional normalization consistent with book constraints
    # Normalize by ranking to prioritize strongest idiosyncratic signals
    return RANK(ZSCORE(raw_signal))