from helper import *

def entrypoint(panel):
    # Unstack required fields
    close = panel['close'].unstack()
    high = panel['high'].unstack()
    low = panel['low'].unstack()
    volume = panel['volume'].unstack()
    ret = panel['ret'].unstack()
    mkt_ret = panel['mkt_ret'].unstack()

    # 1. Price Range Location: Where does the close sit relative to the 20-bar (2-day) range?
    # Use a small epsilon to avoid division by zero
    hi_20 = TS_MAX(high, 20)
    lo_20 = TS_MIN(low, 20)
    range_20 = hi_20 - lo_20
    
    # Position within range [0, 1]
    pos = (close - lo_20) / (range_20 + 0.00001)
    
    # 2. Volume-weighted pressure
    # We look for stocks trading at the top of their range with high volume relative to their 50-bar average
    rel_vol = volume / (TS_MEAN(volume, 50) + 0.00001)
    
    # Asymmetric Pressure: High volume at the top is bullish; high volume at the bottom is bearish.
    # Center the position to [-0.5, 0.5]
    pressure = (pos - 0.5) * rel_vol
    
    # 3. Momentum interaction
    # Add a short-term reversal dampener: subtract the recent 2-bar return
    # and focus on the residual strength over a 10-bar (1-day) window
    signal = TS_MEAN(pressure, 10) - SHIFT(ret, 1)
    
    # 4. Market Beta Neutralization
    # Calculate trailing 250-bar beta to the IMOEX
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Final signal is the residual relative to market exposure
    # We subtract the component of the signal that is explained by market moves
    factor = signal - (SHIFT(beta, 1) * mkt_ret)
    
    # Cross-sectional normalization for the ensemble
    # The B2 book will handle the tail selection and projection
    return ZSCORE(factor)