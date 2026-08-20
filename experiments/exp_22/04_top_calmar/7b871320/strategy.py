from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Tanh regime filter with reduced sensitivity (5.0 multiplier)
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 5.0)

    # 2. Risk Control: Parkinson range volatility dampener (30d)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 30)) + 1.0)

    # 3. Residual Momentum Trend (63d)
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)

    # 4. Microstructure: Price pressure relative to VWAP
    price_pressure = (c - vwap) / c.replace(0, 1e-6)

    # 5. Liquidity: Amihud shock (126d)
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 6. Composite Construction: Blend trend, pressure, and liquidity
    raw_signal = (0.5 * trend * usd_regime + 0.3 * price_pressure - 0.2 * liq_shock) * vol_dampener

    # 7. Final non-linear activation and reduced 10-period smoothing to boost responsiveness
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 10), 1.2)

    return RANK(final_signal)