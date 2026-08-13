from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, TS_MEAN, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation signal
    # Measures execution pressure to identify mean reversion opportunities
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Vol-shock adjusted flow conviction
    # Normalized volume flow captures institutional footprints better than raw volume
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Macro-Regime Filter: Capture sensitivity to FX trends
    # Influences theconviction of the flow signal based on USDRUB regime (20-bar trend)
    macro_regime = np.sign(usdrub.diff(20))

    # 4. Overnight Risk Premia: Intraday gap reflection
    # Differentiates overnight news reaction from pure noise
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 5. Composite Alpha generation
    # Using 1.5 power to amplify conviction without over-sensitivity to noise
    raw_signal = (vwap_pressure + gap) * SIGNEDPOWER(flow_conviction * macro_regime, 1.5)

    # 6. Liquidity Impact Filter: Amihud-style friction measure
    # Improves book stability by filtering out erratic turnover names
    amihud_impact = (ret.abs() / (value + 1e-9)).rolling(20).mean()
    liquidity_filter = RANK(amihud_impact)

    # 7. Risk-Managed Scaling: Faster 30-bar vol adjustment
    # More responsive to volatility spikes than original 60-bar window
    vola_scale = TS_STD(ret, 30) + 1e-9
    scaled_signal = raw_signal * liquidity_filter / vola_scale

    # 8. Temporal Smoothing
    # 30-day DECAYLINEAR helps hit the balance between signal persistence and turnover costs
    smoothed = DECAYLINEAR(scaled_signal, 30)

    # 9. Final rank for the beta-neutral projection
    return RANK(smoothed)