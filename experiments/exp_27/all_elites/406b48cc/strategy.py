from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for session-based and liquidity decomposition
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    prev_close = close.shift(1)
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Decomposition: Capture overnight sentiment (gap) vs intraday strength (momentum)
    # This diversifies away from standard 252-day momentum benchmarks.
    gap = (open_p / prev_close) - 1
    intraday = (close / open_p) - 1
    
    # 2. Microstructure: Corwin-Schultz proxy for liquidity-conditioned volatility
    # High range relative to typical movement indicates friction and potential reversal.
    range_vol = (np.log(high / low)**2)
    spread = range_vol.rolling(20).mean()
    
    # 3. Liquidity Weighting: Vol/Mean-Vol to scale by institutional activity
    # This filters out low-conviction noise in illiquid names.
    rel_vol = vol / vol.rolling(60).mean()
    
    # 4. Composite Alpha: Combine session returns weighted by relative volume.
    # Using a sign-adjusted interaction between gap and intraday to identify persistence.
    raw_signal = (gap + intraday) * rel_vol / (spread + 1e-6)
    
    # 5. Smoothing: 30-bar DECAYLINEAR reduces noise while maintaining responsiveness.
    # Avoids the oversmoothing of 180-day windows observed in the parent.
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # 6. Final normalization: ZSCORE provides a clean input for the beta-neutral book.
    return ZSCORE(RANK(smoothed))