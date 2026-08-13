from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 252-day window
    # Extended window to 252d to improve rank stability and reduce turnover
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 2. Information Diffusion: Intraday vs Overnight gap
    # Captures overnight news sentiment vs intraday reversal tendency
    gap = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_signal = RANK(gap - intraday)

    # 3. Liquidity Shock: Relative Amihud measure
    # Captures liquidity-risk premia; more stable than simple VWAP deviation
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_shock = RANK(amihud / TS_MEAN(amihud, 126).replace(0, 1))

    # 4. Volatility Scaling: Normalized Parkinson range
    # 252d window reduces sensitivity to short-term spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 5. Composite signal construction
    # Balanced weights to emphasize trend and gap-diffusion, regularized by volatility
    # Gap component added to differentiate from saturated drift/momentum models
    raw_signal = (0.4 * trend + 0.3 * gap_signal - 0.3 * amihud_shock)
    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)

    # 6. Final cross-sectional ranking
    # Ensures uniform signal distribution and neutralizes outliers
    return RANK(final_signal)