from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary market data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Normalized VWAP-Close pressure
    # Using ZSCORE of RANK to maintain scale-invariance and robustness to outliers
    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))

    # 2. Overnight component: Gap-risk filtering using relative volume
    # Volume conviction helps distinguish between random microstructure noise and genuine sentiment
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Path-quality trend: 21-day momentum filtered by Parkinson volatility
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_damp = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    trend_signal = RANK(mom / (vol_damp + 1e-9))

    # 4. Macro-regime component: USDRUB momentum
    # Modulate composite signal based on the recent trend of the FX rate
    fx_trend = np.sign(fx.diff(21))

    # 5. Composite signal: additive combination of diversified structural signals
    # Sign-conditioned by macro trend to adapt to regime shifts
    raw_signal = (trend_signal + vwap_pressure + overnight_gap) * fx_trend

    # 6. Regime-aware volatility scaling
    # EMA of variance helps smooth scaling factors, reducing noise amplification
    hist_var = EMA(TS_STD(ret, 20)**2, 60)
    vol_adjusted = raw_signal / (hist_var.pow(0.5) + 1e-9)

    # 7. Final factor construction: Capped ZSCORE with increased smoothing depth
    # Capping at +/- 3 mitigates outlier dominance while DECAYLINEAR(25) reduces turnover
    z_capped = ZSCORE(vol_adjusted).clip(-3.0, 3.0)
    final_factor = DECAYLINEAR(z_capped, 25)
    
    return final_factor