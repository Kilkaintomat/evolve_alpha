from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Continuous liquidity-shock metric: replace binary gate with rank-based volume-shock
    # This captures the intensity of liquidity rather than just a threshold crossing
    v_ma = TS_MEAN(vol, 60)
    vol_shock = RANK(vol / v_ma.replace(0.0, np.nan))
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = RANK(gap) * vol_shock

    # 2. Adaptive tail-risk scaler: use 20-bar EMA for responsive downside risk control
    # Shorter window (20 vs 60) detects tail-risk regime changes faster
    neg_move = np.log(l / c_prev).clip(upper=0)
    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 3. Macro-regime anchor: 252-bar trend ensures long-term persistence
    trend = (c / EMA(c, 252)) - 1.0

    # 4. Composite construction: combine gap signal with trend via vol-scaling
    # Rank-based combination forces equal exposure across components
    raw_signal = (gap_signal + RANK(trend)) * vol_scaler

    # 5. Smoothing for turnover reduction: DECAYLINEAR(60) minimizes costs
    return DECAYLINEAR(raw_signal, 60)