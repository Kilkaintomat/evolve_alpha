from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for calculation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate relative turnover to stabilize signal against transient volume spikes
    # Using 60-bar median as the liquidity baseline
    median_turnover = turnover.rolling(window=60).median()
    rel_turnover = turnover / (median_turnover + 1e-9)
    
    # VWAP pressure: (Close - VWAP) / Close
    # Negative values indicate price is under VWAP (selling pressure), positive indicates buying
    vwap_divergence = (close - vwap) / (close + 1e-9)
    
    # Macro regime: 20-day trend of USDRUB to conditionally flip the signal orientation
    # If USDRUB is rising, the signal sign is inverted to account for regime-dependent sensitivity
    macro_trend = usdrub.diff(20)
    regime_flip = (macro_trend > 0).astype(int).replace(0, -1)
    
    # Combine microstructure divergence with liquidity normalization
    # We prioritize names where divergence is extreme relative to their historical turnover
    raw_factor = regime_flip * (vwap_divergence / (rel_turnover + 1e-9))
    
    # Cross-sectional normalization to ensure the factor is rankable and usable for a beta-neutral book
    # rank is needed to handle the cross-sectional ordering requirements of the harness
    return RANK(raw_factor)