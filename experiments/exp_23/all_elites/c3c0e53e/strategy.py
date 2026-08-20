from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core variables for cross-sectional analysis
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Market-residualization to isolate idiosyncratic alpha
    # Removes systemic beta exposure which currently degrades B2 performance
    beta = REGBETA(ret, mkt, 252)
    resid = ret - (beta.shift(1) * mkt)

    # 2. Microstructure edge: Price range and volatility pressure
    # Range-volatility interaction captures liquidity-induced price dislocations
    range_vol = (high - low) / (close + 1e-9)
    
    # 3. Liquidity weighting using turnover and idiosyncratic range
    # Combines range with turnover to highlight high-stress, information-dense trades
    micro_friction = range_vol * turnover
    
    # 4. Residualized Alpha with Liquidity interaction
    # Inverts the sign of idiosyncratic return to capture mean-reversion in thin liquidity
    raw_alpha = -1.0 * (resid * RANK(micro_friction))
    
    # 5. Volatility adjustment to normalize for regime-specific risk
    # Using 5-day window to align with short-term microstructure horizon
    vol = TS_STD(resid, 5)
    scaled_alpha = RANK(raw_alpha) / (vol + 1e-6)
    
    # 6. Smooth the factor to reduce turnover using a 5-day decay
    # Matches the observed information horizon while lowering the regularizer cost
    return RANK(DECAYLINEAR(scaled_alpha, 5))