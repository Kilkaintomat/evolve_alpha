from __future__ import annotations
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Factor mechanism designed to capture cross-sectional microstructure frictions 
    via volume-price correlation, normalized for residual beta risk.
    """
    # Prepare inputs
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Estimate beta and neutralize returns to isolate stock-specific alpha
    # Beta is used to remove the market component, focusing the signal on security-specific noise
    beta = REGBETA(ret, mkt_ret, 250)
    residual_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Capture cross-sectional volume-price divergence
    # Correlation between price returns and trading volume signals microstructure imbalances
    # A negative correlation often indicates buying exhaustion or selling pressure
    micro_friction = TS_CORR(residual_ret, vol, 20)
    
    # 3. Apply smoothing to ensure signal persistence and reduce noise
    # 60-day DECAYLINEAR window provides a balance between responsiveness and stability
    # The goal is to keep rank_autocorr high (~0.9) while improving RankICIR
    smoothed = DECAYLINEAR(micro_friction, 60)
    
    # 4. Standardize the factor cross-sectionally using SCALE
    # SCALE preserves the relative signal dispersion which helps distinguish quality names
    # from speculative ones in the long-only book
    return SCALE(smoothed)