from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary microstructure and price data
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity estimation
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean() # Extended window to reduce noise

    # 2. Path Quality: Relative position to 252-day high to capture trend exhaustion
    # Adds a non-microstructure source of alpha to the ranking
    dist_to_max = close / TS_MAX(close, 252)

    # 3. Abnormal Volume: Liquidity imbalance indicator
    vol_avg = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_avg + 1e-9)

    # 4. Continuous Regime Filter: Tanh-normalized spread of EMAs
    # Replace binary switch with continuous scaling to reduce churn
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(10.0 * (mkt_ema_fast - mkt_ema_slow))

    # 5. Signal construction
    # Combine spread, vol, and path-quality factors
    raw_signal = -1.0 * RANK(cs_spread) * RANK(abnormal_vol) * dist_to_max * regime_filter

    # 6. Final Smoothing: 300-day EMA to strictly limit annual turnover
    # This forces rank stability to satisfy the turnover regularizer
    final_alpha = EMA(RANK(raw_signal), 300)

    return final_alpha