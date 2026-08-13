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
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: USDRUB trend to capture currency-induced regime shifts.
    # Using 252-day trend to align with longer signal horizon.
    usd_regime = SIGN(TS_MEAN(DELTA(np.log(usdrub), 1), 252))

    # 2. Volatility Dampener: Parkinson range smoothed over 252 days for structural risk control.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 252)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 252-day lookback for long-term persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using decay-linear to prioritize recent performance while smoothing over 252 days.
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)) * usd_regime

    # 4. Amihud Liquidity Shock: Idiosyncratic price impact per unit of ruble volume.
    # Using volatility-weighted mean for the Amihud base to adapt to regime shifts.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    vol_weight = EMA(park, 60) + 1e-9
    amihud_mean = TS_MEAN(amihud * vol_weight, 252) / TS_MEAN(vol_weight, 252)
    liq_shock = RANK(amihud - amihud_mean)

    # 5. Gap Component: Overnight return signal to capture informational lags.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 252))

    # 6. Composite Signal Construction: Weights prioritized by stability.
    # vol_dampener ensures risk-adjusted exposure across the cross-section.
    raw_signal = (
        0.50 * trend + 
        0.30 * gap_signal - 
        0.20 * liq_shock
    ) * vol_dampener

    # 7. Final cross-sectional ranking ensures stability of the long-only long-short book.
    return RANK(raw_signal)