from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Computes idiosyncratic conviction alpha via interaction of residual returns and abnormal volume.
    This structure aims to capture non-linear alpha and force idiosyncratic selectivity.
    """
    # Unstack core inputs
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Residual return calculation (idiosyncratic skill isolation)
    # Estimating beta over 60 bars to isolate alpha from market noise
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    
    # 2. Abnormal volume calculation (liquidity conviction filter)
    # Compare current volume against 60-bar median to isolate surprise volume
    med_vol = vol.rolling(60).median()
    abn_vol = vol / (med_vol + 1e-9)
    
    # 3. Cross-sectional interaction (non-linear signal generation)
    # Interaction of rank signals forces the factor to pick stocks with both
    # high idiosyncratic momentum and high volume conviction
    score = RANK(resid) * RANK(abn_vol)
    
    # 4. Final cross-sectional rank for stable long-only book allocation
    # RANK is used instead of ZSCORE to ensure stability in the 50-name cross-section
    return RANK(score)