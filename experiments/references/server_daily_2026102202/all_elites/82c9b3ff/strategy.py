from helper import ZSCORE, DECAYLINEAR

def entrypoint(panel):
    # Extract required components for microstructure analysis
    # Using close, vwap, high, and low to capture intraday liquidity pressure
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")

    # Calculate intraday price deviation relative to the daily range
    # High-Low acts as a volatility normalizer for the VWAP deviation
    # This captures microstructure friction rather than pure price momentum
    range_val = (high - low).replace(0, 1e-6)
    divergence = (close - vwap) / range_val

    # Apply time-series smoothing to reduce high signal churn (autocorr mitigation)
    # DECAYLINEAR gives more weight to recent bars while reducing noise
    smoothed_divergence = DECAYLINEAR(divergence, 10)

    # Cross-sectional Z-score for ranking robustness
    # This ensures the factor is stable across different market regimes
    return ZSCORE(smoothed_divergence)