from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, LOG, CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and volume components for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')  # Access exogenous Brent oil prices
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Parkinson range volatility proxy using log transformation for stability
    # Captured microstructure range independent of directional momentum
    parkinson_vol = LOG(high / low) ** 2
    
    # Volume-weighted price pressure captures intraday mean-reversion signals
    price_pressure = (close / vwap) - 1

    # Macro-conditioning: Calculate rolling sensitivity to Brent oil price
    # This forces the signal to prioritize regimes where oil-sensitivity is high
    oil_beta = CORR(ret, brent, 60)
    
    # Integrated Signal: Combining microstructure volatility with macro-beta tilt
    # Using oil_beta as a multiplier filters for regime-aligned alpha
    signal = parkinson_vol * price_pressure * oil_beta

    # Smoothing the signal with a 45-day window to reduce turnover
    # Consistent with reducing signal churn identified in previous iterations
    smoothed_signal = EMA(signal, 45)

    # Final cross-sectional normalization to ensure rank-robustness
    return ZSCORE(smoothed_signal)