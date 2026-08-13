from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Macro context: USDRUB

    # 1. Microstructure pressure: divergence from the volume-weighted average price
    # Captures short-term mean-reversion in execution flow
    pressure = (close / vwap) - 1.0

    # 2. Beta-neutralization: residualize returns against market movements
    # Use a 60-bar window to adapt to changing market conditions
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 3. Macro-context: calculate the trend in USDRUB to identify FX-sensitive regimes
    # Using a 20-bar EMA to capture the recent direction of the currency
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0

    # 4. Integrate pressure with residual returns and macro-conditioning
    # Condition pressure on residualized momentum and FX trends
    # We use res_ret to ensure we aren't just betting on market beta
    raw_signal = pressure * res_ret * fx_trend

    # 5. Volatility normalization: ensure signal stability across regimes
    # Scaling by rolling std deviation prevents noise from high-vol stocks
    vol = TS_STD(raw_signal, 20)
    norm_signal = raw_signal / (vol + 1e-9)

    # 6. Apply smoothing: filter out high-frequency churn to reduce turnover
    # A 10-bar EMA helps stabilize the rank-order over time
    smoothed_signal = EMA(norm_signal, 10)

    # 7. Final cross-sectional ranking
    # Return the ranked signal to be used as a long-only Alpha factor
    return RANK(ZSCORE(smoothed_signal))