from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed FX trend for regime stability.
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_smooth * 500)

    # 2. Risk Control: 63-day Parkinson volatility to scale exposure.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: Using decay-linear to prioritize persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126) * usd_regime

    # 4. Abnormal Liquidity and Volume factors.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 252)) - 1.0
    vol_conc = (v / TS_MEAN(v.fillna(method='ffill'), 20))

    # 5. Non-linear Interaction: Captures liquidity shocks reinforced by volume.
    # Interaction term helps distinguish signal from random noise.
    liq_volume_interact = liq_shock * vol_conc

    # 6. Composite Signal: Combine trend with interaction term.
    raw_signal = (0.6 * trend - 0.4 * liq_volume_interact) * vol_dampener

    # 7. Final ranking with DECAYLINEAR smoothing to reduce turnover.
    # Smoothing the raw signal improves autocorrelation and reduces regularizer penalty.
    return RANK(DECAYLINEAR(raw_signal, 10))