from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, EMA, TS_MIN, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing; use adj_close for momentum consistently
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid') # Exogenous context: Brent crude

    # 1. Microstructure: Corwin-Schultz spread proxy using High/Low ratio
    hl_ratio = (h / l.replace(0, 1e-9))
    micro_reversal = -ZSCORE(hl_ratio.rolling(5).mean())

    # 2. Overnight component: Gap scaled by volume conviction
    gap = RANK((o / c.shift(1)) - 1.0)
    rel_vol = RANK(v / v.rolling(60).mean().replace(0, 1e-9))
    overnight_gap = ZSCORE(gap * rel_vol)

    # 3. Trend Quality: Parkinson-range normalized momentum
    parkinson = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = 1.0 / (EMA(parkinson, 20) + 1e-9)
    momentum = (c / c.shift(20) - 1.0)
    trend_signal = ZSCORE(momentum * vol_norm)

    # 4. Short-term Reversal: Distance to 5-day minimum, weighted higher for signal strength
    # Dampened by local volatility to avoid over-trading high-vol names
    dist_to_min = ZSCORE((c / TS_MIN(c, 5).replace(0.0, np.nan)) - 1.0)
    vol_damp = 1.0 / (TS_STD(ret, 10) + 1e-9)
    reversal_component = ZSCORE(dist_to_min * vol_damp)

    # 5. Macro-Conditioned Tilt: Rolling Beta to BRENT
    # Captures sensitivity to energy shocks as a structural diversification factor
    macro_tilt = ZSCORE(CORR(ret, brent, 40))

    # 6. Composite construction: Additive aggregation with boosted reversal weight
    # Combining signals to leverage microstructure, momentum, reversal, and energy macro-sensitivities
    raw_signal = trend_signal + vwap_pressure_component(vwap, c) + overnight_gap + 0.8 * reversal_component + 0.3 * micro_reversal + 0.3 * macro_tilt

    # 7. Final ranking with DECAYLINEAR smoothing to manage signal persistence
    return RANK(DECAYLINEAR(raw_signal, 20))

def vwap_pressure_component(vwap, c):
    # Helper to quantify institutional VWAP liquidity leakage
    return ZSCORE((vwap - c) / (c + 1e-9))