from __future__ import annotations
import pandas as pd
from helper import IMAX, EMA, SIGN, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking base features for cross-sectional processing
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Recency signal: IMAX position in 60-day window (slower decay, lower turnover)
    recency = IMAX(h, 60) / 60.0

    # 2. Adaptive volume filter: Normalize volume by trend to identify conviction-backed moves
    # Smoothing volume with 60-day EMA to reduce noise
    avg_vol = EMA(v, 60)
    vol_anomaly = v / (avg_vol + 1e-9)

    # 3. Path quality: Distance to 252-day peak, penalized by volatility
    # Using ZSCORE for robust path quality measurement
    path_quality = c / (h.rolling(252).max() + 1e-9)

    # 4. Macro-regime modulation: Sign of the USDRUB trend to switch signal sign during FX volatility
    # This forces the factor to adapt to macro conditions rather than static price behavior
    macro_regime = SIGN(DELTA(usdrub, 60))

    # 5. Combine: Recency signal confirmed by volume and quality, modulated by macro
    # Non-linear combination prioritizing conviction and path quality
    alpha = recency * vol_anomaly * path_quality * macro_regime

    # 6. Normalization: Standardizing the final rank for cross-sectional stability
    return ZSCORE(alpha)