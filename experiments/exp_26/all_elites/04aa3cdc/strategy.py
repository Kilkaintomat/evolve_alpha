from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitive signals for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Overnight Sentiment: Captures gap-based mean reversion
    # Decomposes the overnight price change vs intraday trend
    gap = (open_p / close_prev) - 1.0
    
    # 2. Trend Momentum: Volume-weighted EMA to capture conviction
    # Use 60-day EMA to smooth signal and reduce turnover churn
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 60)

    # 3. Microstructure Reversion: Close-to-VWAP divergence
    # Captures mean reversion as a hedge against trend continuation
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Volatility Scaling: Parkinson range dampener
    # Non-linear power transform (sqrt) to better penalize idiosyncratic noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 5. Macro Regime Tilt: USDRUB trend as an additive regime filter
    # Use as a sign-flipper/multiplier for the total signal
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_tilt = 1.0 - RANK(fx_trend.abs())

    # 6. Signal Synthesis: Combine mechanisms with ZSCORE
    # Additive synthesis balances trend-momentum, gap, and microstructure reversal
    # ZSCORE forces cross-sectional stationarity before final ranking
    raw_signal = (ZSCORE(trend) - ZSCORE(gap) - 0.5 * ZSCORE(micro_reversion)) * vol_gate * macro_tilt

    # 7. Final Ranking for beta-neutral execution
    # RANK ensures cross-sectional uniformity across the 50-name liquid pool
    return RANK(raw_signal)