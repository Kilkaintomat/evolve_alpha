from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Macro-Conditioning: FX trend scale
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs()) # Penalize macro volatility

    # 2. Hybrid Trend Momentum: Using longer windows for stability
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 10) # Smoother conviction
    trend = 0.3 * DECAYLINEAR(ret * vol_conviction, 120) + 0.7 * DECAYLINEAR(ret * vol_conviction, 252)

    # 3. Volume-Weighted Overnight Gap: Normalized by trailing volatility
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * (vol / (TS_MEAN(vol, 60) + 1e-9)) / (TS_STD(ret, 20) + 1e-9)

    # 4. Risk Gate: Log-softened Rank gate on trailing volatility
    # Replaced Parkinson range with a more stable risk metric to avoid signal zeroing
    risk_metric = TS_STD(ret, 60)
    vol_gate = 1.0 / (1.0 + np.log1p(RANK(risk_metric)))

    # 5. Liquidity-Weighted Microstructure: Enhanced with log-transformed Amihud
    # Using log-transformation to prevent dominance of extreme illiquidity
    amihud = np.log1p(ret.abs() / (value + 1e-9))
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * (1.0 - RANK(amihud))

    # 6. Signal Synthesis: Combined with increased smoothing to curb turnover
    raw_signal = (0.5 * ZSCORE(trend) - 0.4 * ZSCORE(micro_reversion) + 0.1 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Return ranked signal with increased EMA window for better autocorrelation
    return RANK(EMA(raw_signal, 15))