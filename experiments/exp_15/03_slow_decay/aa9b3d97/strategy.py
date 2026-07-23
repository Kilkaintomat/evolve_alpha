from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format; extracting core components for microstructure analysis
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Divergence: (Close - VWAP) / VWAP captures liquidity-sensitive microstructure pressure
    # Close below VWAP often suggests accumulation/buy-side urgency, while above suggests distribution pressure
    divergence = (c - vw) / (vw + 1e-12)

    # Macro-trend bias: Use the 60-day trailing mean change of USDRUB to condition the model
    # This introduces a macro-tilt to differentiate from standardized momentum/reversal clones
    macro_trend = usdrub.rolling(60).mean().diff(30).apply(lambda x: (x > 0).astype(float) * 2 - 1)

    # Apply heavy 90-day DECAYLINEAR smoothing to satisfy the signal_turnover_ann goal (<10x)
    # This forces the signal to be slow and smooth, drastically reducing annual turnover from the parent's level
    smoothed_signal = DECAYLINEAR(divergence, 90) * macro_trend

    # Perform cross-sectional rank normalization as the final alpha factor
    # This stable distribution ensures consistent top-K selection despite varying volatility environments
    return RANK(smoothed_signal)