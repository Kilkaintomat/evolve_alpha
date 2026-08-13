from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight Gap component: Captures info diffusion discontinuities
    # Scaled by volume to ensure it represents high-conviction moves
    gap = (open_px / close_lag) - 1.0
    gap_signal = gap * (vol / vol.rolling(60).median())
    
    # 2. Intraday Conviction component: Price-Volume trend alignment
    # Tracks price and volume synchronization to identify sustainable moves
    intraday = (close / open_px) - 1.0
    conviction = TS_CORR(intraday, vol, 20)
    conviction_signal = intraday * conviction
    
    # 3. Additive signal synthesis
    # Avoiding multiplicative blending to prevent tail-sensitivity and noise amplification
    raw_signal = gap_signal + conviction_signal
    
    # 4. Smoothing: Increased EMA span to 60 to improve recency-adjusted performance
    # Addresses high turnover (65.5) and improves signal decay horizon
    smoothed_signal = EMA(raw_signal, span=60)
    
    # Return RANK to ensure stable cross-sectional distribution
    # Beta-neutral projection is performed downstream by the harness
    return RANK(smoothed_signal)