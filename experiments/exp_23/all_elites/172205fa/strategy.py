from __future__ import annotations
import pandas as pd
from helper import TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, TS_STD, RANK, LOG
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary data components
    lo = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    
    # Use LOG of volume to dampen outliers and normalize cross-sectional scale
    log_vol = LOG(vol + 1.0)
    
    # Calculate microstructure pressure: close vs vwap, sector-neutralized
    # This captures deviations from volume-weighted fair values
    pressure = INDNEUTRALIZE(vw, sec)
    
    # Build a stable signal using correlation between price and volume-weighted flow
    # Extend decay horizon to 15-20 bars to prioritize persistent alpha over high-frequency noise
    t1 = DECAYLINEAR(TS_CORR(lo, TS_MEAN(val, 20), 10), 15)
    
    # Apply volatility-based scaling using a 20-day standard deviation to stabilize output
    # This mitigates the poor tail performance identified in the Martin ratio analysis
    vol_scale = TS_STD(lo, 20) + 1e-9
    
    # Combine the microstructure signal with volume-weighted magnitude
    # Normalize by volatility to focus on consistent regime-aligned moves
    raw_signal = (t1 - (pressure / vol_scale)) * RANK(log_vol)
    
    # Return the smoothed signal, ensuring deterministic rank-based output
    return DECAYLINEAR(raw_signal, 20)