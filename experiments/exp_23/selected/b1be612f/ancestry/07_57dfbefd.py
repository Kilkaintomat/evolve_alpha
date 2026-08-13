from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from the panel to wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Normalize intra-day price position into a 0-1 range, adding stability constant
    range_denom = (h - l) + 1e-6
    price_pos = (c - l) / range_denom

    # Condition price position with relative volume to highlight liquidity-driven pressure
    # We divide by mean volume to avoid scale dependency
    v_rel = v / TS_MEAN(v, 20)
    signal = price_pos * v_rel

    # Apply DECAYLINEAR to smooth the signal over 20 days, reducing churn
    smoothed_signal = DECAYLINEAR(signal, 20)

    # Incorporate macro trend conditioning: multiply by USDRUB 20-day change trend
    # This forces the factor to lean into prevailing FX-market regimes
    usd_trend = (usd - usd.shift(20)) / usd.shift(20).abs()
    
    # Return the final conditioned signal as a cross-sectional ranking oscillator
    # Multiplying by trend ensures we only participate in trends supported by macro context
    return smoothed_signal * usd_trend