from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and liquidity data
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Liquidity-adjusted Momentum: Replace noisy vol-weighted returns with turnover-normalized returns
    # Uses 60-day median turnover to filter for stocks that are consistently liquid
    ret = (adj_close / adj_close.shift(1)) - 1.0
    liquidity_filter = turnover.rolling(60).median()
    liquidity_adjusted_mom = ret / (liquidity_filter + 1e-9)
    
    # Smooth over 40 bars to reduce high-frequency churn and improve turnover regularizer
    momentum = EMA(liquidity_adjusted_mom.rolling(40).mean(), span=40)

    # 2. Macro-Regime Alignment: Use signed daily currency moves as a gate for momentum
    # Aligning with short-term currency trends captures regime-specific alpha
    macro_gate = usdrub.pct_change(1).rolling(5).mean()
    factor = momentum * macro_gate

    # 3. Final Cross-Sectional Ranking
    # ZSCORE normalization ensures stability, rank transformation bounds the signal for portfolio construction
    return RANK(ZSCORE(factor))