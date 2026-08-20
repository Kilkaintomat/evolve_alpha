from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, SHIFT, ZSCORE, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Capture overnight sentiment using the gap between open and previous close
    # This is a distinct alpha source from intraday mean reversion
    overnight_gap = o - SHIFT(c, 1)
    
    # Condition the gap signal by the short-term market trend (5-day)
    # This helps align individual stock gaps with broader market regime shifts
    market_trend = TS_MEAN(mkt, 5)
    trend_condition = (market_trend > 0).astype(int) * 2 - 1
    raw_signal = overnight_gap * trend_condition
    
    # Use ZSCORE normalization instead of noisy volatility proxies
    # This ensures consistency across the 50-name liquid universe
    normalized_signal = ZSCORE(raw_signal)
    
    # Apply linear decay to the signal to enforce persistence and reduce turnover
    # Increased to 40 days to improve the RankIC decay horizon and stability
    smoothed_factor = DECAYLINEAR(normalized_signal, 40)
    
    # Return the final rank as the alpha factor
    return RANK(smoothed_factor)