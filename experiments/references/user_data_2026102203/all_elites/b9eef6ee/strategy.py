from helper import *

def entrypoint(panel):
    """
    Computes a VWAP-deviation factor.
    The mechanism identifies names whose closing price significantly deviates from 
    their VWAP, suggesting transient liquidity imbalances (mean reversion).
    """
    # Extract required fields for microstructure analysis
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Calculate the price deviation ratio (close / vwap - 1)
    # A positive deviation suggests the stock was bid up relative to its average daily execution price
    # A negative deviation suggests the stock was sold down relative to its average daily execution price
    price_gap = (close / vwap) - 1
    
    # We want to bet on the mean reversion of this gap.
    # Therefore, we negate the gap: high positive gaps should underperform (sell/short),
    # and negative gaps should outperform (buy/long).
    raw_signal = -price_gap
    
    # Apply a 5-day decay linear smoothing to reduce noise while maintaining responsiveness 
    # to recent microstructure changes, avoiding the high churn of 1-day signals.
    # DecayLinear is used here to give more weight to the most recent liquidity observations.
    smoothed_signal = DECAYLINEAR(raw_signal, 5)
    
    # Return the factor as a wide matrix.
    # The harness will perform cross-sectional ranking on this matrix.
    return smoothed_signal