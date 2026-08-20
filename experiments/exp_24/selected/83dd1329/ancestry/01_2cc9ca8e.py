from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Calculate raw range-based signal: high-low difference normalized by volume
    # This captures short-term price pressure relative to liquidity
    range_sig = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-9)
    
    # Normalize by trailing 20-day volatility to manage drawdown risk
    # Dividing by volatility ensures the factor does not over-allocate to high-vol names
    vol_norm = TS_STD(ret, 20)
    signal = range_sig / (vol_norm + 1e-9)
    
    # Use a larger SMA window (40 days) to increase signal autocorrelation
    # This slows down the signal turnover, reducing costs in the long-only book
    return SMA_CN(signal, 40, 2)