from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread (10-day mean)
    spread = (np.log(high / low) ** 2).rolling(window=10).mean()

    # 2. VWAP Pressure component: Close relative to VWAP
    # Captures intraday buying pressure that often mean-reverts
    vwap_pressure = (close / vwap) - 1.0

    # 3. Overnight Gap Reversal component
    # Captured as the overnight return; often exhibits mean-reversion
    gap = (open_p / close.shift(1)) - 1.0

    # 4. Trend and Volatility components
    # Using 20-day mean return for trend and 5-day Parkinson for risk-scaling
    trend = ret.rolling(window=20).mean()
    parkinson = (np.log(high / low) ** 2).rolling(window=5).mean()

    # 5. Composite signal construction
    # Combine trend, pressure, and gap, using volatility to penalize risky lottery assets
    raw_alpha = (RANK(trend) - RANK(vwap_pressure) - RANK(gap)) / (parkinson + 1e-6)

    # 6. Beta neutralization to isolate alpha from market-driven noise
    beta = REGBETA(ret, mkt_ret, 252)
    neutral_alpha = raw_alpha - (beta.shift(1) * RANK(mkt_ret))

    # 7. Final ranking and aggressive smoothing (span=5) to improve responsiveness
    # Shorter span reduces the high-autocorrelation issue observed in parent
    factor = RANK(neutral_alpha).ewm(span=5).mean()

    return factor