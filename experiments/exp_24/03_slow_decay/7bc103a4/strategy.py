from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for microstructure calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate relative price position within the daily range (intraday mean reversion target)
    # Adding small eps to avoid division by zero in flat ranges
    range_val = h - lo
    rel_pos = (c - lo) / (range_val + 1e-9)
    
    # Capture price-volume interplay using correlation of price and volume
    # This signals abnormal flow behavior often preceding reversals
    pv_corr = CORR(c, v, 20)
    
    # Raw signal construction: interact relative range position with P/V correlation
    # Inverting the signal logic based on observed RankIC sign regression
    raw_signal = -1.0 * (rel_pos * pv_corr)
    
    # Volatility normalization: divide by trailing 20-day volatility of returns
    # This penalizes high-variance instruments that destabilize the book
    ret = panel['ret'].unstack('secid')
    vol_norm = TS_STD(ret, 20)
    norm_signal = raw_signal / (vol_norm + 1e-9)
    
    # Apply multi-stage EMA smoothing to reduce turnover and increase signal persistence
    # Using a 60-day horizon ensures the signal survives the T+1 execution lag
    smoothed_signal = EMA(EMA(norm_signal, 20), 40)
    
    # Final cross-sectional ranking to generate the alpha signal
    # RANK ensures uniform distribution across the universe per bar
    return RANK(smoothed_signal)