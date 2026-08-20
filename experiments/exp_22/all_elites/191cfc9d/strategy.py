from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Continuous USDRUB regime via tanh of smoothed trend.
    # tanh mapping allows for adaptive exposure without discrete jumps.
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_smooth * 10.0)

    # 2. Risk Control: 21-day Parkinson range for responsive risk adjustment.
    # Using a 21-day window allows the signal to react faster to volatility spikes.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 21)) + 1.0)

    # 3. Residual Performance: Beta-neutral trend using 63-day window.
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = ZSCORE(DECAYLINEAR(res_ret / (TS_STD(res_ret, 21) + 1e-9), 21))

    # 4. Microstructure: VWAP-deviation to capture liquidity pressure.
    # Tactical reversal component capturing intraday mean-reversion.
    vwap_pressure = ZSCORE(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Composite Construction: Adaptive weighting via Z-scored components.
    # Components are combined dynamically to balance trend and tactical microstructure.
    raw_signal = (0.6 * trend + 0.4 * vwap_pressure) * usd_regime * vol_dampener

    # 6. Final Ranking: 10-day decay to balance noise filtering and alpha recency.
    # Reduced decay from 20 to 10 to improve responsiveness to recent market shifts.
    return RANK(DECAYLINEAR(raw_signal, 10))