from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, LOG, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    o = panel["open"].unstack("secid")
    c = panel["close"].unstack("secid")
    pc = panel["close"].unstack("secid").shift(1)
    v = panel["volume"].unstack("secid")
    shares = panel["turnover"].unstack("secid") * v # Proxy for relative volume activity
    
    # Use a longer window to reduce noise and improve persistence
    # Window of 15 days provides better stability for microstructure signals
    window = 15
    
    # Calculate volume change relative to 20-day mean to capture liquidity shocks
    v_ema = EMA(v, 20)
    v_shock = RANK(v / v_ema.replace(0.0, 1.0))
    
    # Augment intraday return with overnight gap to capture microstructure frictions
    # Overnight gap + intraday performance covers more of the daily price transition
    gap = (o - pc) / pc
    intraday = (c - o) / o
    price_action = RANK(gap + intraday)
    
    # Correlation between liquidity shocks and price action over 15 days
    # -1.0 factor captures the tendency for price to move inverse to volume-shock
    raw_signal = -1.0 * TS_CORR(v_shock, price_action, window)
    
    # Apply DECAYLINEAR to smooth the factor and lower turnover regularizer penalty
    # 30-day decay horizon aligns with informational persistence in MOEX data
    final_factor = DECAYLINEAR(raw_signal, 30)
    
    return final_factor