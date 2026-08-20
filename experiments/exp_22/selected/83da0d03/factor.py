from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # c = price, v = volume, r = daily return, usd = FX context
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
    # RSQUARE_T captures trend quality; normalization via rolling 30d
    linearity = RSQUARE_T(c, 30)
    
    # Use relative turnover (volume vs 60d mean) as a proxy for liquidity
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = ZSCORE(turnover_ratio)
    
    # 2. Risk Adjustment: Normalize trend by realized volatility
    # Using 20d standard deviation to prevent high-volatility, low-conviction trends
    vol_norm = TS_STD(r, 20)
    
    # 3. Macro-Conditioning: Gate trend logic with USDRUB performance
    # Captures regime sensitivity in ruble-denominated assets
    macro_gate = (usd / usd.shift(20) - 1.0)
    
    # Composite trend signal incorporating macro and liquidity conditions
    raw_signal = (linearity * vol_weight * macro_gate) / (vol_norm + 1e-9)
    
    # 4. Mitigation: Extend reversal to 21d to reduce turnover
    # Longer reversal window smooths the signal and reduces churn
    rev = ZSCORE(r.rolling(21).sum())
    
    # Final signal combining trend quality and mean reversion
    # Using ZSCORE for better scaling than pure rank
    final_signal = ZSCORE(raw_signal) - 0.2 * rev
    
    # Final cross-sectional ranking
    # Returns the wide matrix of ranked signals ready for execution
    return RANK(final_signal)