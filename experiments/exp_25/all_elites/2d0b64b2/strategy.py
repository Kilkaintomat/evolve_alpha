from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SLOPE_T, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to memory-efficient wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Abnormal Turnover: Institutional liquidity shock signal
    # Captures deviations from recent liquidity patterns
    abnormal_turnover = turnover / (TS_MEAN(turnover, 60) + 1e-9)

    # 2. Macro Tilt: Interaction with FX regime
    # Scales alpha based on USDRUB trends to capture macro sensitivity
    usdrub_trend = SLOPE_T(usdrub, 60)
    macro_tilt = usdrub_trend

    # 3. Microstructure: Parkinson Range for volatility normalization
    # Parkinson range is a more efficient volatility estimate than std
    parkinson = np.square(np.log((h + 1e-9) / (l + 1e-9))) / (4 * np.log(2) + 1e-9)
    vol_adj = 1.0 / (EMA(parkinson, 20) + 1e-9)

    # 4. Composite signal generation
    # Combining abnormal liquidity shocks with macro-tilted price trend
    # Standardizing via Rank ensures cross-sectional stability
    combined_signal = (RANK(abnormal_turnover) * macro_tilt * vol_adj)
    
    # Final cross-sectional normalization to ensure signal is well-behaved for long-only book
    return RANK(combined_signal)