from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide frame; begin x secid
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Capture overnight gap component for style diversification
    # Overnight returns often capture different microstructure dynamics than daily residuals.
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-12)
    
    # 2. Beta-neutralized residual return (90-day window for stability)
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Amihud-liquidity filter (Absolute Return / Dollar Volume)
    # Filters out noise-driven price moves in illiquid names.
    amihud = abs(ret) / (value + 1e-12)
    liq_filter = 1.0 / (EMA(amihud, 90) + 1e-12)
    
    # 4. Integrate gap and residual return signals
    # Combining these captures both overnight sentiment and persistent intraday momentum.
    raw_signal = (resid_ret + gap) * liq_filter
    
    # 5. Long-window smoothing (126-day EMA)
    # Significantly reduces signal turnover, lowering the turnover penalty in the fitness function.
    final_signal = EMA(raw_signal, 126)
    
    # 6. Rank normalization for cross-sectional stability
    # ZSCORE/RANK ensures the harness receives a consistent, distribution-normalized factor.
    return ZSCORE(final_signal)