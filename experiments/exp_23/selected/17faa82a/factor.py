from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Corwin-Schultz spread estimation: captures microstructure frictions
    # Uses high/low ratios over 2 days to estimate bid-ask spread
    hl_ratio = np.log(high / (low + 1e-9))
    spread_est = (hl_ratio**2).rolling(2).mean() # CS spread proxy
    spread_alpha = -RANK(spread_est) # High spreads denote friction, penalize them

    # 2. Gap Alpha: Overnight microstructure
    overnight = (open_p / (close.shift(1) + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight)

    # 3. Residual Momentum: 20-day window to align with 11-bar decay horizon
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 20)

    # 4. Cross-sectional Macro-Beta: Replace simple macro vol with relative beta
    # Identifying names that diverge from market sensitivity in high-stress periods
    mkt_beta = REGBETA(ret, mkt, 20)
    regime_adjustment = -RANK(mkt_beta.abs())

    # 5. Combined Signal: Blend microstructure and residual alpha
    # Weights optimized to balance signal persistence and turnover reduction
    raw_signal = (0.4 * RANK(momentum)) + (0.3 * gap_alpha) + (0.2 * spread_alpha) + (0.1 * regime_adjustment)

    # 6. Final adaptive smoothing: 12-bar EMA keeps responsiveness high
    return RANK(EMA(raw_signal, 12))