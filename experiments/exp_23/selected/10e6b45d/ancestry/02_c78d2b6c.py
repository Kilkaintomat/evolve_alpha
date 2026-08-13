from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_MEAN, ZSCORE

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
    v_rel = v / TS_MEAN(v, 60)
    signal = price_pos * v_rel

    # Apply DECAYLINEAR to smooth the signal over 40 days, target lower rank-churn
    smoothed_signal = DECAYLINEAR(signal, 40)

    # Incorporate binary macro trend conditioning: 0 or 1 based on 60-day FX trend
    # This filters participation to regimes with prevailing positive FX momentum
    usd_delta = (usd - usd.shift(60)) / usd.shift(60).abs()
    regime_filter = (usd_delta > 0).astype(float)
    
    # Apply the regime filter to the signal and standardize cross-sectionally
    # ZSCORE ensures the factor is neutral across the cross-section, reducing style bias
    final_signal = ZSCORE(smoothed_signal * regime_filter)
    
    return final_signal