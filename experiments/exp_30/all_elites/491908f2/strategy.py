from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for reversal and volume interaction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    d = panel['div_yield'].unstack('secid')

    # Overnight return (prev close to open)
    overnight = (o / SHIFT(c, 1)) - 1
    # Intraday return (open to close)
    intraday = (c / o) - 1
    
    # Reversal target: combine overnight and intraday legs with a negative sign
    # Using the sum of gaps and intraday moves as a mean-reversion signal
    reversal_signal = -(overnight + intraday)

    # Calculate volume-based conditioning factor
    # Higher-than-average volume suggests conviction; use to scale the reversal
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # Incorporate dividend yield as a scaling factor to filter or amplify signals
    # High dividend yield often indicates stable, non-speculative assets
    # We multiply by (1 + d) to condition the signal strength
    conditioned_signal = reversal_signal * abnormal_vol * (1.0 + d)

    # Apply long-window decay to stabilize the signal and minimize turnover costs
    # 120 bars effectively filters transient noise and reduces signal churn
    smoothed_signal = DECAYLINEAR(conditioned_signal, 120)

    # Return ZSCORE to provide cross-sectional ranking
    # This forces a robust distribution for long-only book construction
    return ZSCORE(smoothed_signal)