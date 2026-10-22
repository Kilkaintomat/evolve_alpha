from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel):
    # Extract necessary price fields for microstructure analysis
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    
    # Calculate the raw microstructure gap (relative price deviation from VWAP)
    # A positive gap indicates late-day buying pressure.
    gap = (close / (vwap + 1e-9)) - 1
    
    # Calculate Parkinson range-volatility (high/low ratio) to normalize price discovery efficiency.
    # Using a small epsilon to prevent division by zero in illiquid names.
    range_vol = (high / (low + 1e-9))
    
    # Normalize the gap by the range volatility. This weights deviations by the efficiency
    # of price discovery: large moves in low-range names are prioritized.
    vol_adj_gap = gap / (range_vol + 1e-9)
    
    # Cross-sectional ZSCORE to remove cross-sectional outliers before temporal smoothing.
    # This stabilizes the ranking distribution.
    z_gap = ZSCORE(vol_adj_gap)
    
    # Apply a 25-day DECAYLINEAR smoothing to significantly reduce signal turnover.
    # The previous 5-day window was overly reactive, causing high trading costs.
    # 25 days provides enough persistence to survive the T+1 fill lag.
    smoothed_signal = DECAYLINEAR(z_gap, 25)
    
    # Return the factor; the harness will perform the final cross-sectional ranking.
    # The signal is not negated as the original VWAP pressure has been observed
    # to provide directional alpha in the long-only book.
    return smoothed_signal