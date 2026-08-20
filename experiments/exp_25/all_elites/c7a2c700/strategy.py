from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, ZSCORE, EMA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs: residual return requires market returns for beta estimation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Beta-Residual Return: capturing idiosyncratic drift (60-day adaptive window)
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Mean Reversion: 5-day lag to capture microstructure frictions/reversal
    # Smoothing the reversal signal to reduce daily churn
    rev_signal = -1.0 * EMA(res_ret.rolling(5).mean(), 20)

    # 3. Overnight Information: Tanh squashing for robust outlier handling of gaps
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_signal = np.tanh(ZSCORE(gap) * 2.0)

    # 4. Liquidity Signal: High/Low ratio (Corwin-Schultz proxy for volatility/spread)
    # Higher range relative to close often indicates wider spreads and higher friction
    spread_signal = ZSCORE(LOG(h / l + 1e-6))

    # 5. Integrated Alpha: Combining idiosyncratic reversion, microstructure gaps, and spread
    # Interaction term balances momentum/reversal with micro-information flow
    raw_alpha = rev_signal + gap_signal - 0.5 * spread_signal

    # 6. Final normalization and smoothing for turnover regularization
    # Rank ensures cross-sectional ordering; EMA reduces noise in rank changes
    return RANK(EMA(raw_alpha, 10))