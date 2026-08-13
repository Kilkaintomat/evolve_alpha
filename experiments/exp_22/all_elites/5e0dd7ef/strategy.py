from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, LOG, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core price/volume components from the panel
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Component A: Volume pressure (2-day log growth rank)
    # Captures liquidity shocks that precede price moves
    vol_signal = RANK(DELTA(LOG(v), 2))
    
    # Component B: Intraday momentum (1-day price return rank)
    # Captures the immediate price reaction to those shocks
    price_signal = RANK((c - o) / o)
    
    # Combining features: Use the correlation framework but output a continuous
    # cross-sectional measure instead of binary, then z-score it.
    # Correlating price momentum with volume changes as in Parent 1.
    raw_alpha = -1.0 * TS_CORR(vol_signal, price_signal, 8)
    
    # Normalize cross-sectionally to ensure mean 0, std 1 before decay
    # This prevents outlier drift across the period.
    z_alpha = ZSCORE(raw_alpha)
    
    # Exponential decay to smooth the signal and reduce daily turnover.
    # Using a 5-bar window to match the observed information decay horizon.
    return DECAYLINEAR(z_alpha, 5)