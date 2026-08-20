from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, ZSCORE, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data components for calculation
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)

    # 1. Trend: Beta-residual style momentum using 30-day slope
    # SLOPE_T captures the directional trend component effectively
    price_trend = SLOPE_T(c, 30)

    # 2. Microstructure: Persistence-based divergence
    # Use DECAYLINEAR to smooth mean reversion, reducing signal turnover compared to TS_MEAN
    divergence = (c - vwap) / (c + 1e-9)
    micro_signal = DECAYLINEAR(divergence, 10)

    # 3. Conviction: Abnormal volume combined with Price-Volume correlation
    # CORR tracks institutional buying/selling conviction, improving signal robustness
    abnormal_v = RANK(v / EMA(v, 60)) * RANK(CORR(v, ret, 20))

    # 4. Volatility Normalization: Stable 60-day EMA range dampener
    # Provides a structural risk control mechanism for the signal
    range_vol = EMA(h / l, 60)
    vol_dampener = ZSCORE(range_vol)

    # 5. Composite Alpha Construction
    # Combine trend and high-conviction microstructure; prioritize low-vol regimes
    raw_signal = (price_trend * abnormal_v) + micro_signal
    final_signal = raw_signal / (1.0 + vol_dampener)

    # 6. Final Ranking: Cross-sectional ordering for long-only book
    return RANK(final_signal)