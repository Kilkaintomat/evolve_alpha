from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack for cross-sectional processing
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

    # 1. Macro Regime: Rank-based scaling for robustness
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
    oil_vol = (brent / brent.shift(1) - 1.0).abs().rolling(60).mean()
    regime_adj = RANK(1.0 / (fx_vol + oil_vol + 1e-4))

    # 2. Residual Momentum: Reduced window to 120 for better responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Overnight Gap Component: Capture non-momentum return inefficiencies
    gap = (close / open_p) - 1.0
    
    # 4. Liquidity Filter: Use Amihud-like turnover stability to prioritize liquid, low-cost names
    amihud = ret.abs() / (val + 1e-6)
    liq_stability = RANK(-amihud.rolling(60).median())

    # 5. Volatility Normalization: Log-scaled Parkinson range to avoid outliers
    parkinson = np.log((high / (low + 1e-6)).clip(1.0001, 5.0))**2
    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)

    # 6. Composite Alpha: Momentum + Gap + Regime/Liquidity constraints
    raw_signal = (momentum + 0.5 * gap) * regime_adj * liq_stability * vol_adj

    # 7. Final ranking for cross-sectional stability
    return RANK(raw_signal)