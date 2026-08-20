from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # extract prices for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # overnight gap: reversal of overnight move (close to open)
    # shift(1) is used to capture the previous day close
    gap = (c.shift(1) - o) / c.shift(1)
    
    # intraday reversal: vwap to close ratio
    # measures intraday pressure; high vwap vs close suggests selling pressure
    intraday = (v - c) / c
    
    # combine components: integrate gap reversal and intraday pressure
    # use ZSCORE to ensure components are on comparable scales
    signal = ZSCORE(gap) + ZSCORE(intraday)
    
    # smooth signal with EMA to lower turnover (autocorr improvement)
    # 10-bar window provides stable signal persistence
    smoothed_signal = EMA(signal, 10)
    
    # final cross-sectional rank for long-only book
    return RANK(smoothed_signal)