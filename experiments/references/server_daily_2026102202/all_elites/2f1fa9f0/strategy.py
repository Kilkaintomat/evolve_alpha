from helper import *

def entrypoint(panel):
    # Extract required fields for microstructure analysis
    # Using close and vwap to capture intraday liquidity pressure
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # 1. Microstructure signal: price deviation from VWAP relative to daily range.
    # Stocks trading below VWAP relative to their range are potential mean-reversion candidates.
    # Range-based normalization stabilizes the signal across different volatility regimes.
    range_vol = (high - low) / (close + 1e-9)
    raw_signal = (close - vwap) / (range_vol + 1e-9)
    
    # 2. Invert the signal: Previous results showed negative RankIC, implying 
    # the factor was capturing the inverse of residual returns. Flipping the 
    # sign aligns the mean-reversion signal with the target.
    inverted_signal = -raw_signal
    
    # 3. Smoothing: Increase EMA span from 20 to 60 days to drastically 
    # reduce signal churn (turnover) and improve signal-to-noise ratio.
    # This directly addresses the turnover regularizer drag.
    smoothed_signal = inverted_signal.ewm(span=60, adjust=False).mean()
    
    # 4. Final cross-sectional normalization: Use ZSCORE to ensure the 
    # ranking is robust and independent of absolute factor magnitude.
    return ZSCORE(smoothed_signal)