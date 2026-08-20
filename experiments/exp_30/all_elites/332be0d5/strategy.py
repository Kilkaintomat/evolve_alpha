from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices to calculate overnight vs intraday components
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    
    # Overnight gap signal: captures overnight sentiment
    gap = (open_p - close_lag) / close_lag
    
    # Intraday move: captures daily price discovery
    day_move = (close - open_p) / open_p
    
    # Volatility normalization: divide by rolling 20-bar intraday volatility
    # This ensures that gaps are evaluated relative to recent price regimes
    vol_norm = TS_STD(day_move, 20) + 1e-6
    
    # Liquidity scaling: use turnover ratio to filter signal strength
    # High turnover ensures the gap is driven by broad market interest rather than noise
    turnover = panel['turnover'].unstack('secid')
    liq_factor = EMA(turnover, 20)
    
    # Combined signal: gap relative to volatility, weighted by liquidity
    # The signal is smoothed over 60 bars to reduce execution churn
    raw_signal = (gap / vol_norm) * liq_factor
    
    # Long-term EMA smoothing (60 bars) to enforce persistence and reduce turnover cost
    # This directly addresses the high turnover regularizer penalty observed in lineage
    return EMA(raw_signal, 60)