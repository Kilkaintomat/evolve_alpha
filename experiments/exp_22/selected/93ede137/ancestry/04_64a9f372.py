from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Volume-conditioned overnight gap signal
    # Only activate during high-volume regimes to improve signal quality
    rel_vol = vol / TS_MEAN(vol, 60)
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = gap * (rel_vol > 1.0).astype(float)

    # 2. Asymmetric tail-risk scaler
    # Parkinson vol using only negative returns/down-moves to focus on drawdown risk
    neg_move = np.log(l / c_prev).clip(upper=0)
    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(down_vol, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 3. Macro-regime trend
    # Use a longer EMA trend to reduce style clone correlation
    trend = (c / EMA(c, 252)) - 1.0

    # 4. Composite construction
    # Combine gap signal and trend, weighted by the asymmetric vol scaler
    raw_signal = (RANK(gap_signal) + RANK(trend)) * vol_scaler

    # 5. Smoothing for turnover reduction
    # Using a 60-bar window to ensure persistence and lower turnover reg
    return DECAYLINEAR(raw_signal, 60)