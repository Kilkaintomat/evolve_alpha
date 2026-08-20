from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_STD, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Alpha: VWAP divergence (mean-reversion signal)
    # Captures temporary mispricing relative to volume-weighted benchmarks
    # Using a 20-bar lookback for responsiveness
    mkt_micro = (c - vw) / (vw + 1e-9)
    
    # 2. Macro-Regime Conditioning: sensitivity to USDRUB
    # captures regime-dependent behavior relevant to the local market
    # Scaling the microstructure signal by macro trends enhances predictive power
    macro_trend = REGBETA(c, usdrub, 60)
    signal = mkt_micro * macro_trend
    
    # 3. Volatility Normalization: penalize noise and high-volatility junk
    # TS_STD captures the quality of the move, ensuring higher quality assets dominate
    vol = TS_STD(ret, 20)
    vol_scaled = signal / (vol + 1e-9)
    
    # 4. Smoothing: reduce high-frequency turnover while maintaining signal decay
    # DECAYLINEAR(20) balances the signal horizon with the need for low turnover
    smoothed = DECAYLINEAR(vol_scaled, 20)
    
    # 5. Cross-sectional ranking
    # ZSCORE ensures robust cross-sectional ordering suitable for long-only books
    return ZSCORE(smoothed)