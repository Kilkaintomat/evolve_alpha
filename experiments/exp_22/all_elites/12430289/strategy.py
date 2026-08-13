from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs to wide format
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Residual Momentum: Subtract market beta exposure to capture idiosyncratic skill
    # Using a standard 250-day window for beta estimation as per requirements
    beta = REGBETA(close.pct_change(1), mkt_ret, 250)
    resid_ret = close.pct_change(1) - (beta.shift(1) * mkt_ret)
    mom = resid_ret.rolling(20).mean()
    
    # 2. Risk normalization: Use Parkinson range volatility (High/Low) to penalize lottery-like volatility
    # This provides a more robust denominator for cross-sectional ranking
    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
    vol_norm = EMA(parkinson_vol, 20)
    
    # 3. Macro-Conditioning: Multiply by the sign of the USDRUB trend (60-day)
    # This allows the factor to flip its bias based on FX-driven macro regimes
    fx_trend = np.sign(usdrub.rolling(60).mean().diff(60))
    
    # 4. Composite signal creation
    # Rank the momentum and divide by normalized range volatility
    raw_signal = RANK(mom) / (vol_norm.rank(axis=1) + 1e-9)
    conditional_signal = raw_signal * fx_trend
    
    # 5. EMA decay to balance signal responsiveness and signal turnover
    # 15-bar window is used to reduce over-persistence (autocorr_raw reduction)
    final_factor = EMA(conditional_signal, 15)
    
    return final_factor