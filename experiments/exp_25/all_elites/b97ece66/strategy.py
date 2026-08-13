from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_CORR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP divergence as a measure of price-exhaustion
    divergence = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Parkinson Volatility: Weight signals by local volatility to manage risk during high-turbulence regimes
    parkinson = ((LOG(high / (low + 1e-9)))**2) / (4 * np.log(2))
    vol_weight = TS_MEAN(parkinson, 20)
    
    # 3. Abnormal Volume: Using LOG transform to clip extreme volume spikes
    adv60 = TS_MEAN(volume, 60)
    abn_vol = LOG((volume / (adv60 + 1e-9)) + 1.0)
    
    # 4. Macro-tilt: Correlation of return to USDRUB to identify FX-sensitive regimes
    macro_tilt = TS_CORR(ret, usdrub, 60)

    # 5. Multiplicative integration: Filtered signal
    # Divergence is moderated by volume conviction and regime-specific FX tilt
    raw_alpha = (divergence / (vol_weight + 1e-9)) * abn_vol * macro_tilt

    # 6. Smoothing: 90-bar window to reduce annual turnover and align with 126-bar blocks
    smoothed_alpha = DECAYLINEAR(raw_alpha, 90)

    # Final cross-sectional ranking provides a stable, low-churn Alpha factor
    return RANK(smoothed_alpha)