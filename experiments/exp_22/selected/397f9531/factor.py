from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # c = price, v = volume, r = daily return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
    # RSQUARE_T measures the quality of the price trend over 30 days
    linearity = RSQUARE_T(c, 30)
    
    # 2. Amihud liquidity measure (return/value) to capture price impact
    # Replaces simple volume rank with a volume-weighted liquidity risk measure
    amihud = (r.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    liquidity_weight = 1.0 / (TS_MEAN(amihud.fillna(method='ffill'), 60) + 1e-9)
    
    # 3. Volatility-Normalization: Penalize high-volatility price trends
    # Use a 20d standard deviation to calculate risk-adjusted trend intensity
    vol_norm = TS_STD(r, 20)
    
    # Combine linearity with liquidity confirmation, normalized by realized volatility
    raw_signal = (linearity * RANK(liquidity_weight)) / (vol_norm + 1e-9)
    
    # 4. Dynamic Refresh: Incorporate 21-day mean-reversion with non-linear scaling
    # SIGNEDPOWER(..., 0.5) dampens extreme outliers while maintaining signal sign
    rev = RANK(r.rolling(21).sum())
    nonlinear_rev = np.sign(rev) * np.abs(rev)**0.5
    
    # 5. Composite signal: trend-following with liquidity/volatility constraints and reversal refresh
    # The subtraction of the reversal term helps to prevent trend stagnation
    final_signal = RANK(raw_signal) - 0.2 * nonlinear_rev
    
    # Final cross-sectional ranking
    # Returns the wide matrix of ranked signals ready for execution
    return RANK(final_signal)