from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations; using adj_close for return calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure normalized by RANK to handle outliers
    # Measures intraday price divergence as a proxy for liquidity-driven pressure
    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))

    # 2. Overnight component: Gap-risk filtering using relative volume
    # Multiplicative interaction ensures gap signals are only acted upon when volume supports the move
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_conviction = RANK(gap) * RANK(rel_vol)

    # 3. Momentum trend: Short-term trend capture (60-day window)
    trend_signal = RANK(ret.rolling(60).sum())

    # 4. Parkinson range regime indicator: capturing volatility-of-volatility
    # Smoothed via EMA to provide a stable local regime signal, helping suppress speculative noise
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = RANK(EMA(parkinson, 20))

    # 5. Composite signal: additive combination of diversified structural signals
    # The negative weight on volatility regime helps avoid high-risk regimes
    raw_signal = trend_signal + vwap_pressure + overnight_conviction - 0.5 * vol_regime

    # 6. Regime-aware volatility scaling: using a longer-term variance estimator
    # Using 252-day window for denominator stability to prevent factor magnitude inflation
    hist_var = EMA(TS_STD(ret, 20)**2, 252)
    vol_adjusted = raw_signal / (hist_var.pow(0.5) + 1e-9)

    # 7. Final factor construction: Capped ZSCORE with increased smoothing depth
    # Capped at +/- 3 mitigates outlier dominance, DECAYLINEAR(30) significantly reduces churn
    z_capped = ZSCORE(vol_adjusted).clip(-3.0, 3.0)
    return DECAYLINEAR(z_capped, 30)