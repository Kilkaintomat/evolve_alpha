from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, EMA, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: close for price, ret for alpha, high/low for spread, usdrub for macro
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz spread liquidity proxy: (log(H/L))^2
    # Captures microstructure inefficiencies through price range volatility
    # Using a 20-bar rolling window to capture recent liquidity gaps
    spread = (np.log(high / (low + 1e-9)))**2
    liq_alpha = -TS_MEAN(spread, 20) # Liquidity premium: lower spread is better

    # 2. Continuous Macro Regime: Sensitivity to USDRUB
    # Replaced binary sign with rolling correlation to capture regime-switching exposure
    # 60-bar window provides enough signal stability
    regime_sens = CORR(ret, usdrub, 60)

    # 3. Idiosyncratic Alpha: Beta-residual return
    # Isolate stock-specific return from macro market noise
    # Residualizing against mkt_ret to focus on idiosyncratic signals
    beta = (CORR(ret, mkt_ret, 60) * TS_STD(ret, 60) / (TS_STD(mkt_ret, 60) + 1e-9))
    res_ret = ret - beta * mkt_ret.shift(1)

    # 4. Integrate signals: Additive combination with non-linear liquidity gating
    # Additive structure prevents magnitude dominance; liq_alpha acts as a persistent weight
    raw_alpha = (res_ret + regime_sens) * (1.0 + liq_alpha)

    # 5. Persistence Enforcement: DECAYLINEAR(40)
    # Reduced window from 120 to 40 to improve responsiveness while keeping it slow enough for costs
    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)

    # Final ranking for long-only book construction
    return RANK(smoothed_alpha)