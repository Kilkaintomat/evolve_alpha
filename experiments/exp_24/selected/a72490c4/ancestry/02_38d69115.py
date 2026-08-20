from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, EMA, CORR, RSQUARE_T, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Trend persistence using R-squared (20-day)
    trend_consistency = RSQUARE_T(c, 20)

    # 4. New Mechanism: Overnight gap return (log scale)
    # Captures non-intraday information diffusion
    overnight_gap = np.log(o / (prev_c + 1e-9))

    # 5. Macro Regime: Broad market participation scaling
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_mask = np.tanh(10.0 * (mkt_ema_fast - mkt_ema_slow))

    # 6. Raw Alpha Construction
    # Added overnight_gap weight (0.3) to diversify against reversal/momentum
    raw_signal = (-0.3 * RANK(cs_spread)) + (-0.2 * RANK(abnormal_turnover)) + (0.5 * RANK(trend_consistency)) + (0.3 * RANK(overnight_gap))
    raw_signal = raw_signal * regime_mask

    # 7. Final Smoothing: 90-day DECAYLINEAR to lower signal turnover
    # Stabilizes the ranking path and reduces execution costs
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # Return final rank
    return RANK(smoothed_signal)