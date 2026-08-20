from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core pricing components
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Decompose microstructure: overnight gap (open/prev close) and intraday divergence (close/vwap)
    # Overnight gap captures reactive liquidity; intraday divergence captures mean-reversion pressure
    overnight_gap = (open_price / close.shift(1)) - 1.0
    intraday_divergence = (close - vwap) / (vwap + 1e-9)
    
    # 2. Extract macro-regime sensitivity to USDRUB to condition the microstructure signal
    # This ensures the signal is adaptive to local market volatility regimes
    macro_beta = REGBETA(close, usdrub, 60)
    
    # 3. Combine components into a regime-sensitive raw alpha
    # Using ZSCORE to normalize cross-sectionally before aggregation
    raw_signal = (ZSCORE(overnight_gap) + ZSCORE(intraday_divergence)) * macro_beta
    
    # 4. Volatility normalization using rolling TS_STD to suppress noise in high-volatility regimes
    vol_norm = raw_signal / (TS_STD(ret, 20) + 1e-9)
    
    # 5. Smoothing via 60-day DECAYLINEAR to reduce turnover and meet the 10x target
    # Extended window (60) compared to previous (20) to stabilize rank autocorrelation
    smoothed = DECAYLINEAR(vol_norm, 60)
    
    # 6. Final cross-sectional normalization provides the signal for the long-only book
    return ZSCORE(smoothed)