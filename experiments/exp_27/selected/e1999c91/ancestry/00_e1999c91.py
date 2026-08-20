from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vol = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity frictions which are often mean-reverting.
    # Using log of ratio squared as estimator for spread.
    spread_proxy = (np.log(high / low) ** 2)

    # 2. Volatility-weighting
    # Use TS_STD of close as a denominator to scale signal by regime volatility.
    # This prevents high-vol stocks from dominating the ranking noise.
    vol_norm = TS_STD(close, 20) + 1e-9
    
    # 3. Abnormal Liquidity component
    # Log-transform volume to reduce skewness and emphasize relative spikes.
    # Combining with spread_proxy captures liquidity-constrained price formations.
    raw_signal = (spread_proxy / vol_norm) * np.log(vol + 1e-6)

    # 4. Temporal smoothing (65 bars)
    # Extending decay reduces signal churn observed in lineage (autocorr 0.867 -> 0.9+).
    # This aligns the alpha horizon with the beta-neutral book execution lag.
    smoothed = DECAYLINEAR(raw_signal, 65)

    # 5. Final ranking for beta-neutrality
    # ZSCORE ensures stability of the book weights across the cross-section.
    return ZSCORE(RANK(smoothed))