from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Smoothed Macro-Conditioning: USDRUB trend to capture currency-induced regime shifts.
    # Using 252d EMA of DELTA to provide a smooth, continuous regime weight.
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 252)
    usd_regime = np.tanh(usd_smooth * 100)

    # 2. Volatility Dampener: Parkinson range smoothed over 252 days for structural risk control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 252)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 500-day DECAYLINEAR to improve persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 500)) * usd_regime

    # 4. Abnormal Amihud Liquidity Shock: Idiosyncratic price impact relative to local norm.
    # Captures significant liquidity anomalies rather than cross-sectional levels.
    amihud = res_ret.abs() / v
    liq_shock = RANK((amihud / TS_MEAN(amihud, 252)) - 1.0)

    # 5. Volume Concentration: Capture institutional flow intensity.
    # High relative volume indicates potential institutional interest.
    vol_conc = RANK(v / TS_MEAN(v, 20))

    # 6. Gap Component: Overnight return signal to capture informational lags.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 500))

    # 7. Composite Signal Construction: Weights prioritized by structural stability.
    # Added volume concentration to the alpha mix to enrich signal dimension.
    raw_signal = (
        0.40 * trend + 
        0.20 * gap_signal - 
        0.20 * liq_shock +
        0.20 * vol_conc
    ) * vol_dampener

    # 8. Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(raw_signal)