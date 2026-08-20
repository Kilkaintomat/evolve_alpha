from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Price-to-VWAP divergence (mean-reversion indicator)
    # Normalizing with ZSCORE to allow safe cross-sectional aggregation
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap: Capture liquidity shifts from market close to open
    # This captures overnight sentiment distinct from intraday trend data
    gap = ZSCORE((o / (c_prev + 1e-9)) - 1.0)
    
    # 3. Microstructure: Amihud-style illiquidity measure to penalize high-cost trades
    # We use this as a weight (inverse) to prioritize high-liquidity names
    amihud = np.abs(ret) / (val + 1e-9)
    liquidity_weight = 1.0 / (TS_MEAN(amihud, 20) + 1e-9)

    # 4. Integrated Signal Construction
    # Combine the microstructure pressure and gap with liquidity weighting
    raw_signal = (pressure + gap) * liquidity_weight

    # 5. Persistence Enforcement: DECAYLINEAR to balance responsiveness/turnover
    # A 30-day window provides a standard horizon for microstructure mean-reversion
    smoothed_alpha = DECAYLINEAR(raw_signal, 30)

    # 6. Final cross-sectional ranking
    # RANK ensures ordinal stability and normalization
    return RANK(smoothed_alpha)