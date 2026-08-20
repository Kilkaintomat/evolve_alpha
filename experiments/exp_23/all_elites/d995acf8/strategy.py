from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure and sentiment analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure friction: Corwin-Schultz spread proxy (from H/L ratio)
    # Captures liquidity demand pressure; high spreads often predict short-term reversals.
    cs_spread = np.log(h / l)**2
    
    # 2. Overnight sentiment: Gap signal
    # Captures jump-risk and institutional sentiment changes overnight.
    gap = (o / c.shift(1)) - 1
    
    # Combine microstructure and sentiment signals
    raw_signal = cs_spread + gap
    
    # 3. Beta-neutralization: Remove market beta exposure 
    # This forces the factor to capture idiosyncratic alpha.
    beta = REGBETA(raw_signal, mkt, 252)
    residual = raw_signal - beta.shift(1) * mkt
    
    # 4. Persistence control: Apply 20-day decay to balance speed with turnover costs
    # Reduced the window from 60 to 20 to increase responsiveness (addressing rigid autocorrelation)
    smoothed = DECAYLINEAR(residual, 20)
    
    # 5. Risk normalization: Scale by volatility to prioritize stable regimes
    vol = TS_STD(ret, 20) + 1e-6
    final_factor = smoothed / vol
    
    # 6. Cross-sectional ranking for long-only book stability
    return RANK(final_factor)