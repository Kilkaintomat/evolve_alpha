from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Capture execution pressure via VWAP deviation
    # (close - vwap) / vwap captures short-term mean reversion around the volume-weighted average
    vwap_dev = (c - vwap) / (vwap + 1e-9)

    # 2. Beta-residualization
    # Explicitly remove market-correlated return components using 252-day trailing regression
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 3. Macro-Conditioned Volatility Scaling
    # Parkinson range uses high/low spread to calculate volatility, more robust than return-based std
    parkinson = (h / l).rolling(20).apply(lambda x: (x.apply(lambda y: y**2).mean())**0.5)

    # 4. Integrate residual returns with execution pressure
    # We prioritize names where the residual return is trending against the vwap deviation
    # This captures the 'pressure' anomaly where price diverges from institutions without support
    raw_signal = -1.0 * vwap_dev * EMA(residual_ret, 10)

    # 5. Final Ranking with Volatility Scaling
    # Scale by Parkinson to penalize high-volatility, low-quality moves
    factor = RANK(raw_signal) / (parkinson.replace(0, 1e-9))

    return RANK(factor)