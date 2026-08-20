from __future__ import annotations
import pandas as pd
from helper import RANK, SHIFT, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Liquidity pressure: (Price - VWAP) / Price captures intraday mean-reversion
    # Positive values imply price is extended from the average execution price
    liquidity_pressure = (close - vwap) / close
    
    # 21-day Reversal: Capture mean reversion over a stable window
    # Longer window (21 vs 5 days) reduces noise and turnover
    reversal = -1.0 * (close / SHIFT(close, 21) - 1.0)
    
    # Price-volume interaction to filter out low-conviction movements
    # Signals that coincide with price trends are generally more robust
    vol_price_trend = TS_CORR(close, panel['volume'].unstack('secid'), 20)
    
    # Composite signal: Combine pressure, reversal, and trend-correlation
    # We rank components individually to make them scale-invariant before combination
    raw_signal = RANK(liquidity_pressure) + RANK(reversal) + RANK(vol_price_trend)
    
    # Final smoothing: DECAYLINEAR over 60 bars to reduce churn
    # This is critical to lower the turnover regularizer and stabilize the Martin ratio
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    return RANK(smoothed_signal)