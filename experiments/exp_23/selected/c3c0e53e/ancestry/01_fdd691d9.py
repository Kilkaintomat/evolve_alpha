from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight Gap component: Captures overnight sentiment/information
    # This is distinct from intraday momentum and reduces style correlation
    gap = (close / open_p - 1)

    # 2. VWAP Divergence: Measures microstructure dislocation from volume-weighted price
    div = (close / vwap - 1)

    # 3. Abnormal Volume: Identify liquidity shocks (ratio of current volume to 20-day EMA)
    # This acts as a conviction weight for the signal
    avg_vol = EMA(vol, 20)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Integrate components: Signal = (Gap + Divergence) * Volume intensity
    # This hybrid signal structure exploits information in both overnight and intraday phases
    combined = (gap + div) * abnormal_vol

    # 5. Smooth with 20-day DECAYLINEAR to improve responsiveness vs the previous 60-day lag
    # This significantly increases signal fluidity and captures short-term alpha decay
    smoothed = DECAYLINEAR(combined, 20)

    # 6. Final cross-sectional ZSCORE to standardize output
    # Ensures market neutrality and robustness to cross-sectional outliers
    return ZSCORE(smoothed)