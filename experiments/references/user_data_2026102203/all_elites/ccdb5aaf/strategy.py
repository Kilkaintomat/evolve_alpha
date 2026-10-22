from helper import *

def entrypoint(panel):
    # Extract core components for microstructure analysis
    # Using adj_close for momentum and high/low for volatility estimation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate daily price pressure: (Close / VWAP) - 1
    # This captures the intraday divergence from the average trade price.
    pressure = (close / vwap) - 1
    
    # Smooth the pressure signal to reduce turnover and focus on persistent microstructure friction.
    # Using a 20-bar decay window to align with standard liquidity regimes.
    smoothed_pressure = DECAYLINEAR(pressure, 20)
    
    # Estimate Parkinson Range volatility to condition the signal quality.
    # We use the log of the high/low range to handle scale; 20-day rolling window.
    # This filter penalizes signals in high-noise environments.
    range_vol = (high / (low + 1e-9)).rolling(20, min_periods=10).mean()
    
    # Combine the smoothed microstructure pressure with a volatility-based filter.
    # We take the negative because positive pressure relative to VWAP suggests
    # overbought conditions likely to mean-revert.
    factor = -smoothed_pressure / (range_vol + 1e-6)
    
    # Rank the factor cross-sectionally to convert to a robust alpha signal.
    # RANK ensures the distribution is uniform, making it invariant to absolute price scales.
    return RANK(factor)