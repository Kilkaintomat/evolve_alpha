from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Institutional flow conviction (volatility-adjusted)
    # Normalizing volume by 60d mean captures liquidity shocks
    vol_ma = TS_MEAN(v, 60)
    vol_norm = v / (vol_ma + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 2. Institutional execution pressure: Close vs VWAP
    # Measures institutional pressure over 20-bar window
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 3. Intraday momentum (Open to Close)
    # Replaces overnight gap for higher signal-to-noise ratio in intraday signal
    intraday_momentum = (c - o) / (c + 1e-9)

    # 4. Composite Alpha with tail-amplification
    # SIGNEDPOWER(..., 1.5) provides robust tail separation without excessive noise
    raw_signal = (vwap_pressure + intraday_momentum) * SIGNEDPOWER(flow_conviction, 1.5)

    # 5. Liquidity-impact filter: 20-bar rolling Amihud
    # Dynamic ranking provides stability for beta-neutral projection
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
    liq_filter = RANK(amihud)

    # 6. Regime-aware volatility scaling
    # Normalize by trailing 60d standard deviation to adapt to high-vol regimes
    vola_scale = TS_STD(ret, 60) + 1e-9
    scaled_signal = raw_signal * liq_filter / vola_scale

    # 7. Temporal Smoothing: 50-day window to minimize churn
    # Longer EMA target lowers turnover penalty and improves book stability
    smoothed = DECAYLINEAR(scaled_signal, 50)

    # 8. Final cross-sectional rank for stable projection
    return RANK(smoothed)