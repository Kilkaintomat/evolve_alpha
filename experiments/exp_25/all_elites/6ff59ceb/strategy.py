from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price bars
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Capture the overnight gap (Close-to-Open return)
    # This captures overnight microstructure frictions distinct from daytime trends
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 2. Capture the intraday reversal (Open-to-Close return)
    # Mean reversion mechanism: sell intraday strength, buy intraday weakness
    intraday_ret = (c - o) / (o + 1e-9)
    
    # 3. Combine with sign-inversion for reversal effect
    # A negative correlation to recent intraday moves drives mean-reversion
    raw_alpha = -1.0 * (overnight_gap + intraday_ret)
    
    # 4. Smoothen the signal to reduce signal churn/turnover costs
    # Reduces the turnover penalty by penalizing rapid oscillations in the rank
    smoothed_alpha = EMA(raw_alpha, 5)
    
    # 5. Final cross-sectional ranking
    # Normalization via ZSCORE handles cross-sectional scaling before ranking
    return RANK(ZSCORE(smoothed_alpha))