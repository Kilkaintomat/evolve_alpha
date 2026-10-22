from helper import RANK, ZSCORE, SCALE

def entrypoint(panel):
    """
    Computes a microstructure alpha based on the deviation of the closing price
    from the daily Volume-Weighted Average Price (VWAP).
    
    Mechanism: Higher close relative to VWAP implies late-day buying pressure,
    suggesting a continuation of latent demand in the short term. We rank this
    cross-sectionally to identify relative alpha.
    """
    # Extract close and vwap to calculate intraday price pressure
    # Using unstack to align data in (begin x secid) format for cross-sectional operations
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Calculate the ratio of close to vwap. A value > 1 indicates price was pushed 
    # up late in the session, which often leads to follow-through in the next session.
    # We add a small epsilon to avoid potential division by zero if vwap is missing.
    vwap_pressure = close / (vwap + 1e-9)
    
    # We use a trailing mean of the pressure to smooth out daily volatility, 
    # ensuring the signal captures a consistent trend rather than noise.
    # Using a 5-day window to remain sensitive to short-term micro-structural shifts.
    smoothed_pressure = vwap_pressure.rolling(5, min_periods=3).mean()
    
    # Cross-sectional ranking to turn the signal into a relative factor.
    # The harness measures Spearman RankIC, so raw magnitudes matter less than ordering.
    factor = RANK(smoothed_pressure)
    
    # Return the ranked factor matrix for the simulation harness.
    return factor