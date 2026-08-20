from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, ZSCORE, EMA, TS_STD, DECAYLINEAR, CORR, REGRESI

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum Replacement: 20-day trend-reversal (short-term mean reversion)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Reversal signal: negative trend suggests future recovery
    reversal_signal = -1.0 * DECAYLINEAR(resid_ret, 20)

    # 2. Lead-lag Alpha: 5-day lagged returns regressed against market moves
    # Captures delayed institutional positioning
    ret_lag5 = ret.shift(5)
    # Extract residual of lag-return against market (using REGRESI helper)
    lead_lag = REGRESI(ret_lag5, mkt, 5)

    # 3. Microstructure: Corwin-Schultz spread (range-based) for liquidity suppression
    hl_ratio = np.log(high / low.replace(0, 1e-8))**2
    spread = hl_ratio.rolling(20).mean()

    # 4. Composite Ranking: Map all components to RANK before combination
    # This ensures stationarity and prevents outlier dominance
    combined_raw = RANK(reversal_signal) + RANK(lead_lag) - 0.5 * RANK(spread)

    # 5. Smoothing and Final Normalization
    # Increased agility by reducing EMA window to 10 bars
    smoothed_signal = EMA(combined_raw, 10)
    
    return ZSCORE(smoothed_signal)