from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR, RANK, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and cache for computation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight vs Intraday Decomposition
    # Overnight gap captures different microstructure frictions than intraday pressure
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    
    # 2. Beta-Neutralization
    # Explicitly remove market-correlated returns to isolate idiosyncratic liquidity-strain
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Microstructure Strain
    # Measure liquidity strain on residual returns using volume-normalized range
    # SIGNEDPOWER dampens extreme outliers to keep the factor robust
    strain = SIGNEDPOWER(resid_ret / (v + 1e-6), 0.5)
    
    # 4. Volatility Normalization
    # Target downside risk to stabilize the signal during drawdowns
    vol_scale = TS_STD(ret.mask(ret > 0, 0), 20) + 1e-9
    
    # 5. Combined Signal Construction
    # Interaction of overnight information, residual returns, and liquidity
    base_signal = (gap * resid_ret) + strain
    scaled_signal = base_signal / vol_scale
    
    # 6. Optimized Smoothing
    # Reduced window (45 -> 30) to improve recency-weighted RankICIR and reduce lag
    return DECAYLINEAR(RANK(scaled_signal), 30)