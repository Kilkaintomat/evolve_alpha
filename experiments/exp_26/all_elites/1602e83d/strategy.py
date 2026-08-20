from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_RANK, DECAYLINEAR, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs to wide format
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight gap metric to capture intraday microstructure informational advantage
    gap = np.log(open_price / close.shift(1))
    
    # 2. Amihud-style reversal signal: CORR(Close, Volume) reflects liquidity pressure
    # High corr often precedes mean reversion; 20-bar window balances responsiveness
    corr_pv = CORR(close, volume, 20)
    
    # 3. Volatility normalization using Parkinson range to dampen noisy, high-vol regimes
    # Range-based vol is more efficient than standard deviation for microstructure
    parkinson_vol = (np.log(high / low) ** 2).rolling(20).sum() / (4 * 20 * np.log(2))
    
    # 4. Integrate components: Gap reversal, Liquidity pressure, and Vol-scaling
    # Using negative correlation as a reversal signal and negative gap as mean reversion
    raw_signal = (-gap) * (-corr_pv / (parkinson_vol + 1e-9))

    # 5. Smooth the signal using DecayLinear to reduce churn and align with persistence
    # Turnover regularization is critical for keeping costs low within the book
    smoothed_signal = DECAYLINEAR(raw_signal, 40)

    # 6. Rank/Zscore to ensure cross-sectional robustness for beta-neutral construction
    return ZSCORE(smoothed_signal)