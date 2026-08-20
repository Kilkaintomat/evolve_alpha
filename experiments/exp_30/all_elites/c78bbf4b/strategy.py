from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, DELTA
import numpy as np

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-residualized return (idiosyncratic component)
    # Compute 250-bar trailing beta to isolate stock-specific alpha
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Pure liquidity-flow mechanism (Amihud-style impact)
    # Measure price impact per unit of ruble turnover, smoothed over 60 bars
    # High impact relative to turnover suggests liquidity-constrained price discovery
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_flow = 1.0 / (amihud + 1e-9)

    # 3. Macro-conditioned regime component
    # Use tanh to provide a continuous, smooth interaction between FX trend and alpha
    # Captures regime-specific demand/risk-appetite shifts
    macro_trend = DELTA(usdrub, 20) / (usdrub.rolling(60).std() + 1e-9)
    macro_regime = np.tanh(macro_trend)

    # 4. Multiplicative aggregation
    # Combine idiosyncratic alpha with liquidity-flow and macro-regime conditioning
    # Multiplicative structure avoids the noise cancellation of additive summing
    raw_signal = res_ret * liquidity_flow * macro_regime

    # 5. Low-pass filter for persistence and turnover management
    # Use a longer window to reduce churn and stabilize the ranking for the 3bp execution cost
    smoothed_alpha = DECAYLINEAR(raw_signal, 250)

    # 6. Final cross-sectional ranking
    return ZSCORE(smoothed_alpha)