from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Residual Momentum: Use DECAYLINEAR(120) for stability and persistence
    # Slower decay reduces churn while maintaining structural trend information
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    momentum = DECAYLINEAR(resid_ret, 120)
    
    # 2. Overnight Gap Alpha: Decompose movement into gap vs intraday
    # Captured as log-return of open vs previous close
    gap = np.log(open_p / close.shift(1) + 1e-6)
    gap_signal = ZSCORE(gap)
    
    # 3. Macro Regime Filter: Use 60-day FX volatility to adjust signal strength
    # Longer window prevents excessive flips in signal confidence
    fx_change = (usdrub / usdrub.shift(1) - 1.0)
    fx_vol = fx_change.rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 10)
    
    # 4. Composite Alpha: Combine momentum and gap signals, regime-adjusted
    # Multiplicative interaction prioritizes stocks with consistent momentum AND gap behavior
    raw_signal = (momentum + 0.3 * gap_signal) * regime_adj
    
    # 5. Final normalization to ensure robustness in rank-based execution
    # ZSCORE forces consistent cross-sectional distribution every bar
    return ZSCORE(raw_signal)