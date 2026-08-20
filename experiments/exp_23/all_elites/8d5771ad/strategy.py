from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Flow Persistence: captures structural trend rather than transient spikes
    # Using 252 bars for mean volume provides a stable baseline for institutional presence
    avg_val = val.rolling(252).mean()
    abnormal_turnover = val / (avg_val + 1e-6)
    flow_signal = RANK(abnormal_turnover)

    # 2. Residual Momentum: Idiosyncratic trend capture
    # Extended decay to 200 bars to align with information horizon decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 200)

    # 3. Regime Stability Gate: Smoother volatility-based regime neutralizer
    # Using 120-day volatility trend to filter regimes instead of short-term noise
    vol_trend = ret.rolling(120).std()
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_trend).clip(0, None))

    # 4. Signal Synthesis: Combining institutional persistence with residual momentum
    # Weights balanced for persistence over short-term alpha
    raw_signal = (0.6 * RANK(momentum) + 0.4 * flow_signal) * regime_gate

    # 5. Final Normalization: Ensuring stable cross-sectional coverage
    # RANK ensures uniform distribution across the 50-name cross-section
    return RANK(EMA(raw_signal, 20))