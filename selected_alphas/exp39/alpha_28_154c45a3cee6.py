from __future__ import annotations

import pandas as pd
import numpy as np

# Import all available operators from the helper module
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data fields to wide (begin x secid) format
    # Using adj_close (ac) for total return calculations to handle splits/dividends
    ac = panel["adj_close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    
    # 1. Faster Idiosyncratic Momentum
    # Residualize hourly returns against the market index over a 20-bar window
    # This captures stock-specific shocks more effectively than raw returns
    idio_ret = REGRESI(ret, mkt_ret, 20)
    # Apply a short-term trend measure to the residuals
    idio_signal = TS_MEAN(idio_ret, 5)
    
    # 2. Continuous Directional Conviction
    # Replace binary (up-dn) with a power-scaled return over 5 bars (half trading day)
    # This preserves the intensity of the price move
    mom_5b = ac / SHIFT(ac, 5) - 1
    directional_conviction = SIGNEDPOWER(mom_5b, 0.5)
    
    # 3. Liquidity weighting using normalized volume
    # We use a 40-bar (4 day) window to identify current bar liquidity relative to recent history
    # RANK() prevents outliers from dominating the cross-section
    rel_vol = RANK(v / TS_MEAN(v, 40))
    
    # 4. Volatility Scaling
    # Normalize the signal by trailing return dispersion (30 bars)
    # This reduces signal strength during high-noise, high-volatility regimes
    vol = TS_STD(ret, 30)
    vol_adj_signal = (directional_conviction * rel_vol) / (vol + 1e-6)
    
    # 5. Composite Signal Synthesis
    # Blend the idiosyncratic shocks with the volume-weighted directional signal
    # ZSCORE ensures both components contribute equally regardless of their native units
    composite = ZSCORE(idio_signal) + ZSCORE(vol_adj_signal)
    
    # 6. Responsive Smoothing
    # Use DECAYLINEAR(30) instead of TS_MEAN to emphasize recent information
    # This addresses the [autocorr_decay] insight by reducing lag and turnover
    smoothed_signal = DECAYLINEAR(composite, 30)
    
    # Final cross-sectional normalization for B2 tail membership selection
    # RANK transforms the signal into a uniform distribution [0, 1]
    return RANK(smoothed_signal)