from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, TS_STD, EMA, RANK, DELTA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Parkinson range volatility (60-day EMA) for robust risk normalization
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)
    
    # 2. Amihud liquidity friction (60-day EMA) to capture baseline illiquidity
    amihud_proxy = EMA(abs(ret) / (turnover + 1e-9), 60)
    
    # 3. Corwin-Schultz spread proxy to capture extra microstructure friction
    # High/Low ratio provides a complementary measure of spread costs
    spread_proxy = EMA(np.log(h / l), 20)
    
    # Combine microstructure signals into a unified liquidity risk premium factor
    micro_signal = (amihud_proxy + spread_proxy) / (vol_smooth + 1e-9)
    
    # 4. Macro-conditioned tilt: Replace slow 252-day trend with 21-day delta
    # Continuous scaling by recent FX trend magnitude increases responsiveness
    macro_trend = DELTA(usdrub, 21) / (usdrub.rolling(21).std() + 1e-9)
    
    # Final signal estimation: combine micro-risk with macro-regime trend
    final_signal = micro_signal * macro_trend
    
    # Cross-sectional RANK to stabilize the ranking and handle cross-sectional outliers
    return RANK(final_signal)