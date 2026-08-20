from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, REGBETA, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')

    # 1. Execution pressure via VWAP deviation
    # Captures mean-reversion around the volume-weighted average price
    vwap_dev = (c - vwap) / (vwap + 1e-9)

    # 2. Beta-residualization
    # Filter out market-correlated return components with 252-day regression
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 3. Amihud Illiquidity Filter
    # Abs(ret) / Value measures impact cost; lower values indicate more robust liquidity
    # We invert this to favor more liquid, reliable price discovery
    amihud = (ret.abs() / (v + 1e-6)).rolling(20).mean()
    liquidity_score = 1.0 / (amihud + 1e-9)

    # 4. Parkinson Volatility Scaling (60-day window for stability)
    # Uses high/low spread for robust volatility estimation
    parkinson = (h / l).apply(np.log).apply(lambda x: x**2).rolling(60).mean().apply(np.sqrt)

    # 5. Integrate and rank
    # Signal: (-1 * VWAP_dev * Residual_Ret) * Liquidity_Score / Volatility
    # The liquidity score acts as a weighting mechanism for conviction
    raw_signal = -1.0 * vwap_dev * EMA(residual_ret, 10) * liquidity_score
    factor = RANK(raw_signal) / (parkinson.replace(0, 1e-9))

    # Final cross-sectional ranking
    return RANK(factor)