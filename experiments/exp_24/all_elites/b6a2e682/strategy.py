from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MIN, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day)
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Path Quality: Intra-day sentiment (Close-Low)/(High-Low)
    intra_day_sentiment = ((c - low) / (high - low + 1e-9))

    # 4. Parkinson Volatility (60-day) to scale risk
    parkinson = (np.log(high / (low + 1e-9))**2).rolling(60, min_periods=20).mean()

    # 5. Composite signal construction using ZSCORE normalization
    # Squashing via tanh prevents extreme signal values from dominating
    s1 = -1.0 * ZSCORE(cs_spread)
    s2 = -1.0 * ZSCORE(abnormal_turnover)
    s3 = 1.0 * ZSCORE(intra_day_sentiment)
    raw_signal = np.tanh(s1 + s2 + s3) / (parkinson + 0.1)

    # 6. Macro Regime: Market trend filter (20/120 EMA spread)
    mkt_ema_fast = EMA(mkt_ret, 20)
    mkt_ema_slow = EMA(mkt_ret, 120)
    regime_filter = (mkt_ema_fast - mkt_ema_slow)

    # 7. Apply regime filter and smooth at 120-bar horizon to reduce turnover
    # Window increased to address high signal_turnover_ann
    final_signal = DECAYLINEAR(raw_signal * regime_filter, 120)

    # Return final cross-sectional rank
    return RANK(final_signal)