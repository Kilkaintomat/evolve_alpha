from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_RANK, TS_CORR, TS_MEAN, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking standard data components for vectorized cross-sectional operations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    c_prev = c.shift(1)
    lo = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = (c / c_prev - 1.0)

    # 1. Abnormal volume for conviction filtering
    # Use 60-day mean to identify persistent active regimes
    adv60 = TS_MEAN(vol, 60)
    abnormal_vol = vol / (adv60 + 1e-9)

    # 2. Refined price-volume interplay (conviction signal)
    # Correlation between returns and volume, captured over 20 days
    conviction = TS_CORR(ret, vol, 20)

    # 3. Microstructure Reversal (Range-based)
    # Captures mean reversion by comparing price to VWAP
    micro_dist = (lo + o) / (2 * vw + 1e-9) - 1.0
    reversal_signal = TS_RANK(EMA(micro_dist, 20), 20)

    # 4. Amihud illiquidity metric
    # Rank-normalized illiquidity captures microstructure cost frictions
    amihud = RANK((ret.abs() / (val + 1e-9)).rolling(60).median())

    # 5. Composite Alpha Generation
    # Combining reversal, conviction, and liquidity to improve cross-sectional IC
    raw_signal = (reversal_signal * 0.3) + (conviction * 0.3) + (amihud * 0.4)
    
    # Apply conviction gating with abnormal volume and normalize
    final_compos = ZSCORE(raw_signal * np.sqrt(abnormal_vol))
    
    # 6. Final Normalization and Smoothing
    # Reduced DECAYLINEAR window to 20 for faster signal adaptation and lower churn
    smoothed_signal = DECAYLINEAR(final_compos, 20)
    
    return ZSCORE(smoothed_signal)