from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices to calculate intraday and overnight components
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = SHIFT(c, 1)
    
    # Overnight return: gap between today's open and yesterday's close
    overnight = (o - prev_c) / prev_c
    # Intraday return: price movement during main session
    intraday = (c - o) / o
    
    # Macro-context: USDRUB trend influence
    usdrub = panel['usdrub'].unstack('secid')
    # Relative FX trend: current level vs 60-bar mean
    fx_trend = (usdrub - TS_MEAN(usdrub, 60)) / TS_STD(usdrub, 60)
    
    # Mechanism: Combine overnight reversal with intraday momentum,
    # conditioned by FX trend to capture regime-sensitive structural alpha.
    # Using ZSCORE to normalize the signal cross-sectionally for stable ranking.
    raw_signal = (intraday - overnight) * (1.0 + fx_trend)
    
    # Return the ranked signal across the cross-section to drive the long-only book.
    # The ZSCORE provides a smooth distribution, reducing turnover compared to binary logic.
    return ZSCORE(raw_signal.rolling(window=10).mean())