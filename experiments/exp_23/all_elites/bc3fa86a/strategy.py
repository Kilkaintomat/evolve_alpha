from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_STD, EMA, RANK, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for high-performance cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: VWAP Deviation as an inefficiency proxy
    # Measures price pressure relative to the daily execution average
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Liquidity Filter: Use rank to normalize volume, preventing outliers
    # Rank-based scaling is more robust than raw volume ratios
    liq_rank = RANK(vol)
    signal_mean_rev = vwap_spread * liq_rank

    # 3. Macro-Condition: USDRUB Sensitivity tilt
    # Replace trend-following with a dynamic correlation to FX risk
    fx_beta = CORR(ret, usdrub, 60)
    macro_tilt = fx_beta
    
    # Combine microstructure reversion with macro-condition
    combined_signal = signal_mean_rev + (macro_tilt * 0.25)

    # 4. Volatility Scaling: Adapt intensity to recent regime risk
    # Parkinson-proxy or TS_STD helps stabilize signal against vol-shifts
    volatility = TS_STD(ret, 20)
    scaled_signal = combined_signal / (volatility + 1e-8)

    # 5. Smoothing: Adjust EMA to 25 to improve responsiveness without excessive turnover
    # 25-day window is more compatible with the target RankICIR_recency
    smoothed_signal = EMA(scaled_signal, 25)

    # 6. Normalize cross-sectionally to ensure robust book holdings
    return RANK(smoothed_signal)