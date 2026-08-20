from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for wide vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Decompose returns into overnight (gap) and intraday (momentum) components
    # Overnight: Captures information discontinuity; Intraday: price momentum
    overnight = (o / c_prev) - 1.0
    intraday = (c / o) - 1.0

    # 2. Volume-Conviction Strength: Use correlation to measure momentum reliability
    # Measures if price movement is supported by trading activity
    conviction = CORR(intraday, v, 60)
    
    # 3. Liquidity weighting using Amihud-style inverse price impact
    # Penalizes crowding by using turnover as a divisor
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_factor = 1.0 / (1.0 + RANK(amihud))

    # 4. Integrate Mechanism: Combine components with specific weights
    # Emphasize conviction-backed momentum over raw gaps
    raw_signal = (0.3 * overnight + 0.7 * (intraday * conviction)) * liq_factor

    # 5. Smoothing: Use DECAYLINEAR 120 to balance persistence and sensitivity
    # This enforces lower turnover compared to shorter windows
    smoothed = DECAYLINEAR(raw_signal, 120)

    # 6. Beta-neutralization: Remove market beta component to isolate idiosyncratic alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral = smoothed - (beta_val.shift(1) * mkt)

    # 7. Volatility Regime-Gate: Use ranked volatility to normalize signal exposure
    # Normalizing by historical distribution prevents extreme responses to spikes
    vol_gate = 1.0 - RANK(TS_STD(mkt, 20).rolling(252).mean())
    final_signal = neutral * vol_gate

    # Return standardized cross-sectional factor
    return ZSCORE(final_signal)