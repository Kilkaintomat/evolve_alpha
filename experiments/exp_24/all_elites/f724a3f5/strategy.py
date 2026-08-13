from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_MAX, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
    # Extended window reduces high-frequency noise in liquidity signal
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Volume as a ratio of 60-day average
    vol_avg = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_avg + 1e-9)

    # 3. Abnormal Turnover (20-day window) to capture short-term liquidity shocks
    # Provides higher-frequency information compared to the 60-day volume signal
    turnover_avg = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_avg + 1e-9)

    # 4. Price-VWAP Divergence (Short-term pressure signal)
    # Captures intraday buying/selling pressure; ZSCORE for cross-sectional normalization
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 5. Path Quality: Relative distance to 252-day high
    max_252 = TS_MAX(high, 252)
    dist_to_high = (c / (max_252 + 1e-9)) - 1.0

    # 6. Macro Regime: Smoother trend filter
    # Using a simple EMA spread to capture regime shifts without tanh overfitting
    mkt_ema_fast = EMA(mkt_ret, 30)
    mkt_ema_slow = EMA(mkt_ret, 120)
    regime_filter = (mkt_ema_fast - mkt_ema_slow)

    # 7. Construct Raw Alpha Signal
    # Blend of structure (dist_to_high), liquidity (cs_spread, abn_vol), and high-freq pressure
    # Added abnormal_turnover to prioritize recent liquidity anomalies
    structural = 0.5 * RANK(dist_to_high) - 0.5 * RANK(cs_spread * abnormal_vol)
    tactical = 0.5 * RANK(pressure) + 0.5 * RANK(abnormal_turnover)
    raw_signal = (structural + tactical) * regime_filter

    # 8. Final Smoothing: Reduced EMA window to 45 days
    # This balances turnover costs with signal agility, targeting lower autocorrelation than 120-day
    smoothed_signal = EMA(raw_signal, 45)

    # Return final cross-sectional rank
    return RANK(smoothed_signal)