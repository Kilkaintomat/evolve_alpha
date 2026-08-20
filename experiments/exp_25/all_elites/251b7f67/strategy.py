from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_CORR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Retrieve necessary data fields for signal construction
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    
    # 1. Responsive beta: 63-bar window to adaptively capture regime-specific risk
    beta = REGBETA(ret, mkt_ret, 63)
    residual_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Microstructure friction: Measure short-term lead-lag between volume and residual returns
    micro_friction = TS_CORR(residual_ret, vol, 20)
    
    # 3. Structural anchor: Price to 252-day peak ratio provides a slow-moving cross-sectional signal
    # This stabilizes the factor ranking over long horizons
    high_252 = panel['high'].unstack('secid').rolling(252).max()
    anchor = (close / high_252)
    
    # 4. Liquidity gate: Suppress signal in extremely low-turnover regimes
    # Median turnover > 1M ruble criterion is handled by harness; here we use turnover ratio to filter
    liq_gate = (turnover > TS_MEAN(turnover, 60)).astype(float)
    
    # 5. Combined alpha: Interaction between microstructure friction and structural anchoring
    # Weighted by the liquidity gate to ensure we only rank liquid names
    raw_alpha = micro_friction * anchor * liq_gate
    
    # 6. Smoothing: Increase to 120-day DECAYLINEAR to target turnover reduction
    # This aligns the decay horizon with the 10x signal turnover target
    smoothed = DECAYLINEAR(raw_alpha, 120)
    
    # 7. Final cross-sectional normalization for the selection book
    return SCALE(smoothed)