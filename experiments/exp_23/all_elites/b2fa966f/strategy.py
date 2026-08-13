from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Lead-Lag Alpha: Correlation between stock return and lagged market return
    # Captured as a proxy for delayed information diffusion
    mkt_lag = mkt.shift(1)
    lead_lag = ret.rolling(20).corr(mkt_lag)
    
    # 2. Microstructure: Normalized VWAP pressure
    # Captures intraday liquidity imbalances
    vwap_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum: 60-day trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Adaptive Liquidity Gate: Sigmoid reduced to 4.0 for stability
    # Allows consistent coverage despite liquidity spikes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_scale = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Non-linear Parkinson Regime Gate
    # Parkinson range reflects intraday volatility for risk management
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))

    # 6. Combined signal construction
    # Lead-lag and momentum are primary alpha drivers
    raw_signal = (0.4 * RANK(lead_lag) + 0.4 * RANK(momentum) - 0.2 * RANK(vwap_imb)) * liquidity_scale

    # 7. Final cross-sectional normalization with robust 60-bar DECAYLINEAR smoothing
    # Longer memory reduces turnover regularizer penalty and improves sustainability
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 60))