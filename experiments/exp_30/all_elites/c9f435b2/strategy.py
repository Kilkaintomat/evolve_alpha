from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for liquidity and volatility calculations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight gap component: captures mean reversion from overnight sentiment
    # Using SHIFT(c, 1) handles the overnight return calculation
    prev_c = SHIFT(c, 1)
    overnight_ret = (o - prev_c) / prev_c
    
    # 2. Intraday return component: captures intraday trend or reversal persistence
    intraday_ret = (c - o) / o
    
    # 3. Amihud-style illiquidity proxy to filter for noise-driven moves
    # We prioritize signals where returns are high relative to dollar turnover
    # Adding a small constant prevents division errors
    amihud = ret.abs() / (v + 1e-6)
    
    # 4. Construct the alpha factor: combine components with an inverse reversal bias
    # We flip the sign of the returns to bet on mean reversion
    raw_alpha = -(overnight_ret + intraday_ret) * amihud
    
    # 5. Apply DECAYLINEAR to smooth the signal without excessive persistence
    # Reducing window from 60 to 10 improves RankIC responsiveness
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 6. Final cross-sectional ZSCORE to stabilize the ranking for the long-only book
    return ZSCORE(smoothed_alpha)