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
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with lengthened decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Volatility Normalization: Parkinson range volatility penalty
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)

    # 5. Liquidity Risk Filter: Amihud-style cost (abs(ret)/value) to favor stable names
    amihud = ret.abs() / (val + 1e-6)
    liq_cost = amihud.rolling(20).median()
    liq_adj = 1.0 / (1.0 + liq_cost * 1000)

    # 6. Composite Alpha Construction: Apply smoothing to reduce turnover
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj * liq_adj
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 7. Final cross-sectional normalization consistent with book constraints
    return RANK(ZSCORE(smoothed_signal))