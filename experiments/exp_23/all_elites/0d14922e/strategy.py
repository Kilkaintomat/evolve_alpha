from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required inputs and unstack to wide frames for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Capture microstructure execution pressure via VWAP vs Close deviation
    # VWAP/Close ratio identifies intraday accumulation or distribution
    pressure = vwap / (close + 1e-12)
    
    # 2. Add regime conditioning using USDRUB trend
    # Normalize the signal by the 20-day trailing trend of the currency
    # This helps in filtering noise during regime transitions
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_scaled_alpha = pressure * usdrub_trend
    
    # 3. Apply smoothing to ensure signal stability and reduce turnover
    # 60-day linear decay reduces sensitivity to high-frequency price shocks
    # which previously caused excessive churn and high turnover penalties
    smoothed_alpha = DECAYLINEAR(macro_scaled_alpha, 60)
    
    # 4. Final cross-sectional ranking
    # Returning the final rank matrix; NaN values are handled by the harness
    return RANK(smoothed_alpha)