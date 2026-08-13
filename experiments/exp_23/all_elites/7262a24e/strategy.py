from __future__ import annotations
import pandas as pd
from helper import RANK, TS_SUM, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate 20-day macro trend for regime filtering (multiplicative factor)
    # SIGN capture the direction, TS_SUM captures the drift of the macro asset
    usd_regime = SIGN(usd - usd.shift(20))

    # Calculate internal momentum: volume-weighted return interaction
    # Using volume (tr) to prioritize institutional flow signals
    momentum_core = TS_SUM(o, 5) * TS_SUM(ret, 5) * TS_SUM(tr, 5)

    # Apply DECAYLINEAR to smooth the signal over a 20-day horizon
    # This replaces the brittle fixed shift, reducing turnover and noise
    smoothed_signal = DECAYLINEAR(momentum_core, 20)

    # Combine the core signal with the macro filter
    # The ranking is now conditioned on the macro regime
    raw_alpha = smoothed_signal * usd_regime

    # Return the cross-sectional ranking to produce the final alpha factor
    return RANK(raw_alpha)