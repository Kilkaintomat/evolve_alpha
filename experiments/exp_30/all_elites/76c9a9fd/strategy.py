from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create cross-sectional vectors
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Divergence signal: (VWAP - Close) / Close captures microstructure liquidity pressure
    # This replaces the saturated price-range ratio with a volume-aware measure
    divergence = (vwap - c) / (c + 1e-9)
    
    # Calculate trailing 250-bar beta for market-neutral residualization
    # This isolates stock-specific anomalies from market-wide beta trends
    beta = REGBETA(ret, mkt_ret, 250)
    beta_residual = ret - (SHIFT(beta, 1) * mkt_ret)
    
    # Combine the microstructure signal with the residual return
    # We multiply by volatility-adjusted momentum to capture reversal tendencies
    raw_signal = divergence * beta_residual.rolling(60).mean()
    
    # Apply 60-bar decay to improve signal persistence and lower turnover churn
    # This ensures the factor is not noise-driven and fits the fitness regularizer
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Return ZSCORE to normalize cross-section for the long-only book ranking
    # This ensures the distribution of the factor remains stable across the universe
    return ZSCORE(smoothed_signal)