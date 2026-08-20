from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence as a measure of price-exhaustion
    divergence = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Abnormal Volume: Filter divergence signals by conviction
    # Normalize volume by 60-day mean to detect institutional interest
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)
    
    # 3. Macro-tilt: Correlation of return to USDRUB to diversify regime exposure
    # This shifts the factor towards FX-sensitive anomalies
    macro_tilt = TS_CORR(ret, usdrub, 60)

    # 4. Multiplicative integration: Filtered signal
    # Using multiplication ensures all signals align before triggering a signal
    raw_alpha = divergence * abn_vol * macro_tilt

    # 5. Smoothing: Balanced decay window
    # Reduce the 60/20 mix to a unified 30-bar window to improve responsiveness
    # while maintaining enough persistence to control signal turnover
    smoothed_alpha = DECAYLINEAR(raw_alpha, 30)

    # Final cross-sectional ranking provides a stable, market-neutral alpha factor
    return RANK(smoothed_alpha)