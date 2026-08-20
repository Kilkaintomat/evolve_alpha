from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Lead-Lag Alpha: Correlation between stock return and lagged market return
    # Captures delayed response to market-wide information
    mkt_lag = mkt.shift(1)
    lead_lag = ret.rolling(20).corr(mkt_lag)
    
    # 2. Microstructure: Normalized VWAP pressure
    vwap_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum: 60-day trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Adaptive Liquidity Gate: 60-day window for faster regime sensitivity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    # Sigmoid scaling for smoother participation
    liquidity_scale = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))

    # 5. Non-linear Parkinson Regime Gate
    # Parkinson range reflects intraday volatility; sigmoid dampens noise
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))

    # 6. Combined signal construction
    # Weighting lead-lag higher to push style diversity
    raw_signal = (0.4 * RANK(lead_lag) + 0.4 * RANK(momentum) - 0.2 * RANK(vwap_imb)) * liquidity_scale

    # 7. Final cross-sectional normalization with responsive EMA
    return RANK(EMA(raw_signal * regime_gate, 5))