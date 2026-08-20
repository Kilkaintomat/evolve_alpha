from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking components to compute microstructure signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Overnight gap captures information shocks relative to the prior close
    # Use 1e-6 to avoid division by zero
    gap = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-6)
    
    # Intraday range acts as a liquidity/volatility normalizer for the gap
    # Distinguishing between information-driven and noise-driven price moves
    intraday_range = (h - l) / (c + 1e-6)
    
    # Signal construction: focus on gap-to-range ratio
    # High gap relative to range indicates potential overreaction prone to reversal
    raw_signal = gap / (intraday_range + 1e-6)
    
    # Smooth with DECAYLINEAR(60) to reduce turnover and focus on structural anomalies
    # 60 bars captures intermediate-term persistence while meeting the churn constraint
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Return negative rank to exploit mean reversion behavior
    # This forces the factor to identify names that should underperform
    return -1 * RANK(smoothed_signal)