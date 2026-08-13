from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) - captures friction
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock
    # Use RANK to bound the signal contribution and reduce volatility
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Market-wide lead-lag: Capture momentum spillover from lagged market return
    # Interaction with mkt_ret.shift(1) captures market-wide information diffusion
    lead_lag = ret * mkt_ret.shift(1)

    # 4. Composite signal using RANK normalization for robustness
    # Squashing via tanh to prevent extreme signal magnitudes
    raw_signal = np.tanh(RANK(-1.0 * cs_spread) + RANK(-1.0 * abnormal_turnover) + RANK(lead_lag))

    # 5. Market Regime: Smoothed EMA spread avoids binary flipping
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = mkt_ema_fast - mkt_ema_slow

    # 6. Final Smoothing: 150-day DECAYLINEAR to hit turnover targets (<10)
    # Increased window length to stabilize signal path and reduce trading costs
    smoothed = DECAYLINEAR(raw_signal * regime_filter, 150)

    # Return final rank
    return RANK(smoothed)