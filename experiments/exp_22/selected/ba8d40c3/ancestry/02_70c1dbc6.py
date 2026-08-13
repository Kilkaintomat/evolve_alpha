from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Continuous FX-regime filter using 20-day trend.
    # Using tanh provides a smooth transition rather than sharp binary flips.
    usd_trend = EMA(DELTA(np.log(usdrub), 20), 40)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Microstructure: Amihud illiquidity shock.
    # Measures idiosyncratic liquidity pressure normalized by historical Amihud levels.
    amihud = (ret.abs() / val).replace([np.inf, -np.inf], np.nan)
    amihud_norm = ZSCORE(amihud - TS_MEAN(amihud, 63))
    # Volume-filter ensures signals are captured in liquid assets.
    rel_vol = val / TS_MEAN(val, 60)
    liq_shock = amihud_norm * ZSCORE(rel_vol)

    # 3. Trend & Reversal Components: Dual-horizon signal.
    # Combining 60-bar momentum with 5-bar mean reversion to capture alpha persistence.
    momentum = ZSCORE(DECAYLINEAR(ret, 60)) * usd_regime
    reversal = -ZSCORE(DELTA(ret, 5))

    # 4. Composite signal creation using diverse indicators.
    # Combining liquidity risk, regime-aware momentum, and short-term reversal.
    raw_signal = 0.5 * momentum + 0.3 * liq_shock + 0.2 * reversal
    
    # 5. Smoothing with reduced decay (20 bars) to improve responsiveness.
    # Reduced from 60 to 20 to lower autocorrelation and improve signal capture.
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # 6. Final cross-sectional ranking.
    return RANK(smoothed_signal)