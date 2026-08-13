from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, EMA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    # Extended window reduces noise and turnover relative to 20-day
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Path Quality: Distance to 252-day high
    # Captures long-term trend exhaustion or momentum anomalies
    max_high = TS_MAX(high, 252)
    path_quality = c / (max_high + 1e-9) - 1.0

    # 3. Abnormal Volume: Volume relative to 60-day average
    vol_avg = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_avg + 1e-9)

    # 4. Market Regime: 60/252 EMA trend difference
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.sign(mkt_ema_fast - mkt_ema_slow)

    # 5. Constructing raw alpha signal
    # Combine microstructure imbalance with path-quality signal
    # Using rank-product structure to force stable distribution
    raw_signal = -1.0 * (RANK(cs_spread) * RANK(abnormal_vol)) + 0.5 * RANK(path_quality)
    raw_signal = raw_signal * regime_filter

    # 6. Volatility Normalization: Trailing 60-day price volatility
    # Replaced Parkinson range with price vol for broader regime stability
    vol_norm = raw_signal / (TS_STD(c, 60) + 1e-9)

    # 7. Smoothing: Increase smoothing to 60 days to stabilize turnover
    # Necessary to maintain high rank autocorrelation and limit churn
    final_alpha = DECAYLINEAR(vol_norm, 60)

    # Final cross-sectional rank for stable, low-turnover allocation
    return RANK(final_alpha)