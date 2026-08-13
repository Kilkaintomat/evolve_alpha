from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, SIGNEDPOWER, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume for microstructure analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Decomposition of Overnight Gap vs Intraday Price Discovery
    # Logic: Overnight gap captures market-open shocks; intraday captures reaction persistence
    overnight = (o / SHIFT(c, 1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Robust Volatility Scaling: Parkinson Range Volatility
    # Using 5-day window for faster adaption to intraday volatility regimes
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(5).mean()
    
    # 3. Liquidity Filtering: Isolate high-liquidity names to avoid noise
    # Thresholding turnover (in rubles) to ensure ranking reflects genuine market interest
    liq_mask = (v.rolling(60).median() > 1e6).astype(float)
    
    # 4. Composite Alpha using non-linear sentiment strength
    # We combine idiosyncratic returns with microstructure signals, scaled by range-vol
    beta = REGBETA(ret, mkt_ret, 21)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Alpha construction: Combine reversal logic with microstructure discovery proxies
    raw_alpha = (SIGNEDPOWER(ZSCORE(intraday - overnight), 1.5) + SIGNEDPOWER(ZSCORE(resid_ret), 1.0)) / (parkinson_vol + 1e-9)
    
    # 5. Liquidity-conditioned smoothing
    # Apply liquidity mask to nullify unreliable signals in illiquid names
    alpha_masked = raw_alpha * liq_mask
    
    # 6. Reactivity Tuning: Use 5-day decay window for high-frequency alpha captures
    # This balances noise reduction with the need for signal reactivity in microstructure anomalies
    smoothed = DECAYLINEAR(alpha_masked, 5)
    
    return RANK(smoothed)