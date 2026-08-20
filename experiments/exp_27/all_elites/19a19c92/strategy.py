from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to analyze microstructure flow
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate daily returns for price movement identification
    ret = close.pct_change()
    
    # Parkinson range volatility as a robust measure of intraday dispersion
    # Use 20-day rolling window to capture current volatility regime
    log_range = (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (y**2) / (4 * 2.302585)))
    vol = log_range.rolling(20).mean().pow(0.5)
    
    # Volume-price divergence as a flow proxy
    # Correlation of return and volume indicates active participation intensity
    # This is less saturated than simple residual momentum
    flow = CORR(ret, volume, 20)
    
    # Weight the flow by inverse Parkinson volatility to prioritize low-noise information
    # Adding small constant to prevent division by zero
    signal = flow / (vol + 1e-6)
    
    # Apply light EMA smoothing to reduce rank churn and turnover costs
    # 15-day window keeps signal responsive but stable enough to minimize regularizer penalty
    smoothed = EMA(signal, 15)
    
    # Return rank for beta-neutral long-short book construction
    # Normalize to cross-section for neutral book projection
    return RANK(smoothed)