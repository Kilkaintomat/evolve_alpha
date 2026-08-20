from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence as a measure of price-exhaustion
    # Captured as deviation to identify mean-reverting microstructure anomalies
    divergence = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Abnormal Volume: Filtered using LOG to dampen extreme volume spikes
    # Clipping normalized volume prevents liquidity shocks from dominating the ranking
    adv60 = TS_MEAN(volume, 60)
    abn_vol = np.log1p(volume / (adv60 + 1e-9))
    
    # 3. Macro-tilt: Correlation of return to USDRUB to diversify regime exposure
    # Provides a structural foundation independent of daily microstructure
    macro_tilt = TS_CORR(ret, usdrub, 60)

    # 4. Additive integration via ZSCORE
    # Additive combination ensures stable signs; ZSCORE aligns scales before final ranking
    raw_alpha = ZSCORE(divergence) + ZSCORE(abn_vol) + ZSCORE(macro_tilt)

    # 5. Smoothing: Increased decay window to 120 for lower turnover
    # Slowing the signal significantly reduces churn costs which were previously penalizing fitness
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)

    # Final cross-sectional ranking provides a stable, market-neutral alpha factor
    return RANK(smoothed_alpha)