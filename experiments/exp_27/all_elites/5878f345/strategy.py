from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation signal
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Flow conviction
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Overnight Risk Premia: Intraday gap
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Amihud-style Liquidity Impact: Abs return per unit turnover
    # Captured as price impact per ruble traded
    amihud_impact = (ret.abs() / (val + 1e-9)).clip(upper=1e-5)
    liquidity_filter = RANK(1.0 / (amihud_impact + 1e-9))

    # 5. Volatility Regime-Switching: Dampen during vol shocks
    # Ratio of 5-day to 60-day volatility to detect sudden regime shifts
    v_short = TS_STD(ret, 5)
    v_long = TS_STD(ret, 60)
    vola_regime = v_short / (v_long + 1e-9)
    vola_scale = 1.0 / (vola_regime + 1e-9)

    # 6. Composite Alpha generation
    raw_signal = (vwap_pressure + gap) * flow_conviction * liquidity_filter * vola_scale

    # 7. Temporal Smoothing: Reduced window for responsiveness
    # 25-bar window balances responsiveness with required churn constraints
    smoothed = DECAYLINEAR(raw_signal, 25)

    # 8. Final cross-sectional rank for stable beta-neutral projection
    return ZSCORE(RANK(smoothed))