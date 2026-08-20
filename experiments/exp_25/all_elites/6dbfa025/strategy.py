from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core metrics for residualization and microstructure
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Estimate beta relative to market to isolate idiosyncratic components
    # Using a 250-bar window provides a stable regression foundation
    beta = REGBETA(ret, mkt_ret, 250)
    residual_ret = ret - (beta.shift(1) * mkt_ret)
    
    # Microstructure friction: Volume-Price sensitivity
    # Measures if price moves are supported by volume; CORR(ret, volume) captures divergence
    # Negative correlation often precedes mean-reversion in liquid markets
    vol_price_corr = CORR(ret, vol, 20)
    
    # Composite alpha: Residual returns combined with volume-price friction
    # We reverse the sign of the composite to align with positive RankIC findings
    composite = -(residual_ret + vol_price_corr)
    
    # Apply heavy smoothing (126-bar) to reduce signal churn to targets
    # This enforces persistence as identified in lineage metrics
    smoothed = DECAYLINEAR(composite, 126)
    
    # Final cross-sectional output normalized to preserve relative strengths
    return RANK(smoothed)