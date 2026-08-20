from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, SHIFT, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure pressure: daily price deviation from VWAP (mean-reversion anomaly)
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Abnormal volume: identify liquidity exhaustion to filter the pressure signal
    # Using 60-day EMA to approximate average institutional liquidity flow
    avg_vol = EMA(turnover, 60)
    abnormal_vol = (turnover / (avg_vol + 1e-9))

    # 3. Macro-conditioning: regime filter using 60-day USDRUB trend
    # Scales the liquidity signal based on FX-implied market stress, using SIGNEDPOWER to dampen extremes
    macro_trend = SIGNEDPOWER(usdrub - SHIFT(usdrub, 60), 0.5)
    
    # 4. Composite signal: integrate pressure, exhaustion, and macro-regime
    # Interaction: pressure is amplified when liquidity is exhausted and consistent with macro stress
    raw_signal = SIGNEDPOWER(pressure, 0.5) * SIGNEDPOWER(abnormal_vol, 0.5) * macro_trend
    
    # 5. Smoothing via DECAYLINEAR to reduce churn and improve stability
    # 90-bar window targets significant reduction in annual turnover costs and improves Martin ratio
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # 6. Final RANK cross-sectional transformation for a stable alpha factor
    # Returns a ranked signal suitable for a long-only book, abstaining on NaN items automatically
    return RANK(smoothed_signal)