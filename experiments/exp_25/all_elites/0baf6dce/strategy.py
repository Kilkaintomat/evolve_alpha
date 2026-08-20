from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_STD, DECAYLINEAR, TS_MEAN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # Primary signal: Intraday price pressure relative to VWAP
    # This captures short-term microstructure flow exhaustion
    pressure = (close / vwap) - 1.0
    
    # Macro-conditioning: Trend of USDRUB over a 60-day window
    # This modulates the signal based on the FX regime, improving cross-sectional tilts
    usdrub_trend = EMA(DELTA(usdrub, 1), 60)
    
    # Microstructure risk: Volume-weighted Parkinson volatility
    # Filtering names with high volatility and poor turnover improves Martin ratio
    parkinson = ((h - l) / close)**2
    micro_risk = DECAYLINEAR(parkinson * turnover, 60)
    
    # Composite Alpha: Pressure tempered by FX-regime and liquidity-volatility
    # We apply decay smoothing to lower turnover and raise rank autocorrelation
    raw_signal = (pressure * usdrub_trend) / (micro_risk + 1e-9)
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Final cross-sectional ranking provides a stable, regime-aware market-neutral factor
    # Rank ensures robustness to outliers in the turnover/volatility data
    return RANK(smoothed_signal)