from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SIGNEDPOWER, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and returns for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight vs Intraday Decomposition
    # Overnight gap captures investor sentiment; intraday drift captures liquidity flow
    overnight = (o / c.shift(1)) - 1
    intraday = (c / o) - 1
    
    # 2. Liquidity-Conditioned Idiosyncratic Signal
    # Use beta-residual return to isolate stock-specific alpha
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)
    
    # Interaction between residual performance and relative volume
    vol_med = v.rolling(60).median()
    vol_ratio = v / (vol_med + 1e-9)
    
    # Non-linear sensitivity to tail residual moves
    # Signed power keeps the direction but amplifies signal magnitude
    drift_signal = SIGNEDPOWER(RANK(resid.rolling(20).sum()), 2) * RANK(vol_ratio)
    
    # 3. Parkinson Range Volatility Normalization
    # Ratio of short-term to long-term range volatility adapts to regime changes
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_norm = parkinson.rolling(20).mean() / (parkinson.rolling(60).mean() + 1e-6)
    
    # 4. Composite Alpha Formulation
    # Combine decomposed returns and liquidity-drift
    raw_alpha = (RANK(overnight) + RANK(intraday) + RANK(drift_signal)) / (vol_norm.pow(0.5) + 1e-6)
    
    # Return ZSCORE of RANK for cross-sectional stability and beta-neutral projection compatibility
    return ZSCORE(RANK(raw_alpha))