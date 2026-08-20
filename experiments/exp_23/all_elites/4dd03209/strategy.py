from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for daily operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic residual momentum: 30-day window
    # Beta estimated on 252-day window to remain stable
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(30).mean()
    
    # 2. Add liquidity-adjusted component (Amihud-style)
    # Normalizing momentum by volume helps filter signals driven by thin trading
    vol_avg = TS_MEAN(v, 30)
    momentum_adj = momentum / (vol_avg + 1e-9)
    
    # 3. Overnight gap signal component
    gap = (o / c.shift(1)) - 1
    
    # 4. Volatility regime scaling using ZSCORE of inverse Parkinson range
    # Parkinson = log(h/l)^2. ZSCORE avoids extreme values of inverse normalization
    parkinson = (np.log(h / l)**2).rolling(20).mean()
    inv_vol = 1.0 / (parkinson + 1e-9)
    scaled_vol = ZSCORE(inv_vol)
    
    # 5. Combine signals: idiosyncratic momentum + gap, modulated by vol-regime
    combined_signal = (momentum_adj + gap) * scaled_vol
    
    # 6. Apply 60-day DECAYLINEAR to smooth factor path and reduce churn
    # Extended window from 20 to 60 significantly lowers signal_turnover_ann
    smoothed_signal = DECAYLINEAR(combined_signal, 60)

    # Return the cross-sectional rank for stable long-only book allocation
    return RANK(smoothed_signal)