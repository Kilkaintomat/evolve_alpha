from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core primitives for signal construction
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volume-Weighting: Identify institutional trend conviction
    # Correlation of returns and volume over 60 bars captures trend-following dynamics
    flow_proxy = CORR(ret, v, 60)
    
    # 2. Long-term Price Momentum: Identify structural drift
    # Using 120-day EMA to normalize current price relative to institutional cost basis
    price_ema = EMA(c, 120)
    momentum = (c / price_ema) - 1.0
    
    # 3. Volatility Normalization: Equalize signal influence across the risk spectrum
    # Standardize individual signal components by their 60-day price variability
    vol_normalization = 1.0 / (ret.rolling(60).std() + 1e-6)
    
    # 4. Composite Alpha Generation: Interaction of trend quality and momentum
    # Gated by volume correlation to ensure movement is supported by liquidity
    raw_signal = flow_proxy * momentum * vol_normalization
    
    # 5. Temporal Smoothing: Aggressive 120-day horizon to reduce churn
    # This forces persistence and minimizes the turnover penalty (regularizer)
    smoothed_alpha = EMA(raw_signal, 120)
    
    # 6. Final cross-sectional rank: Ensure stationarity for beta-neutral projection
    # RANK ensures signal is robust to outliers and cross-sectional scale biases
    return RANK(smoothed_alpha)