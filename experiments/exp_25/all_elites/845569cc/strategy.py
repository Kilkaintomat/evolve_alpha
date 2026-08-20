from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, TS_STD, REGBETA, TS_MEAN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data for wide-format computation
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Alpha: VWAP divergence (mean-reversion signal)
    # Captures temporary mispricing relative to volume-weighted benchmarks
    mkt_micro = (c - vw) / (vw + 1e-9)
    
    # 2. Abnormal volume as liquidity conviction metric
    # Filters for liquidity-driven moves rather than low-conviction noise
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    liquidity_conviction = mkt_micro * rel_vol
    
    # 3. Macro-Regime Conditioning: sensitivity to USDRUB
    # Captures regime-dependent behavior relevant to the local market
    # Scaling the microstructure signal by macro trends enhances predictive power
    macro_trend = REGBETA(c, usdrub, 60)
    signal = liquidity_conviction * macro_trend
    
    # 4. Volatility Normalization: penalize noise and high-volatility junk
    # TS_STD captures the quality of the move, ensuring higher quality assets dominate
    vol_std = TS_STD(ret, 20)
    vol_scaled = signal / (vol_std + 1e-9)
    
    # 5. Smoothing: reduce high-frequency turnover while maintaining signal decay
    # Increased to 60 days to address high turnover regularizer penalty
    smoothed = DECAYLINEAR(vol_scaled, 60)
    
    # 6. Cross-sectional ranking
    # RANK ensures robust cross-sectional ordering suitable for long-only books
    return RANK(smoothed)