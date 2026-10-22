from helper import *

def entrypoint(panel):
    # Extract necessary components for liquidity-aware microstructure analysis
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # Calculate the VWAP pressure: (Close / VWAP) - 1
    # This captures short-term microstructure divergence from the daily volume-weighted average.
    # A positive value suggests buying pressure relative to the day's average trade price.
    vwap_pressure = (close / vwap) - 1
    
    # Calculate relative turnover to weight the pressure by liquidity.
    # Using a 20-bar rolling median to smooth the turnover baseline.
    # This ensures we prioritize stocks where price discovery is most active.
    rolling_turnover = turnover.rolling(20, min_periods=10).median()
    
    # Combine the microstructure signal with liquidity weighting.
    # We apply a decay-linear smoothing to stabilize the signal against daily noise,
    # which helps lower the high signal turnover observed in simple reversal factors.
    raw_signal = vwap_pressure * rolling_turnover
    
    # Final factor is the decay-smoothed signal, capturing persistent microstructure frictions.
    # We take the negative of the signal as the reversal anomaly (mean reversion to VWAP).
    factor = -DECAYLINEAR(raw_signal, 10)
    
    # Return the wide factor matrix; NaNs are handled by the harness.
    return factor