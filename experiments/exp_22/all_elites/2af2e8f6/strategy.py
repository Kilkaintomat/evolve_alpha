from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for institutional pressure computation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Execution Pressure: VWAP deviation
    # Measures divergence between trade price and volume-weighted average as proxy for institutional flow
    vwap_dev = (c - vwap) / (vwap + 1e-9)

    # 2. Idiosyncratic Alpha: Beta-residualized returns
    # Isolate stock-specific return components by removing market beta via 252-day rolling OLS
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 3. Structural Liquidity Filter (Amihud proxy)
    # Normalizes price moves by ruble turnover; penalizes moves that occur without liquidity support
    amihud = np.abs(ret) / (val + 1e-6)
    amihud_factor = RANK(amihud)

    # 4. Parkinson Volatility normalization
    # Range-based vol estimator is more robust to intraday noise than std deviation
    parkinson = (np.log(h / l)**2).rolling(60).mean()**0.5

    # 5. Combined Alpha Mechanism
    # Using DECAYLINEAR to smooth the idiosyncratic return signal and reduce rank churn
    smoothed_alpha = DECAYLINEAR(residual_ret, 20)
    raw_signal = -1.0 * vwap_dev * smoothed_alpha

    # 6. Final signal scaling and cross-sectional normalization
    # Dampen signal in low-liquidity (high amihud) and high-volatility regimes
    factor = RANK(raw_signal) / (parkinson.replace(0, 1e-9) * (1.0 + amihud_factor))

    return RANK(factor)