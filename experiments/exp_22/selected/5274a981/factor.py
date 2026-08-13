from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives; using adj_close for return calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Indicators: 60-day trends in USDRUB and BRENT
    # Used to capture macro-linkages for MOEX stocks
    usd_trend = np.sign(usdrub.diff(60))
    oil_trend = np.sign(brent.diff(60))
    macro_factor = RANK(usd_trend + oil_trend)

    # 2. Beta-neutralized trend component with 252-bar window
    # Longer lookback promotes rank stability and consistency in trend following
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Volatility scaling: Rank-based persistence dampener
    # Replaces unstable division by Parkinson ratio with a multiplicative RANK scalar
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = RANK(EMA(park, 20) / (EMA(park, 252) + 1e-9))

    # 4. Liquidity-weighted smoothed gap signal
    # 120-day smoothing reduces responsiveness to intraday microstructure noise
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))

    # 5. Composite signal construction
    # Weighted ensemble, heavily emphasizing trend persistence and macro-regime filtering
    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal + 0.2 * macro_factor) * (1.0 - 0.5 * vol_dampener)

    # Final ranking ensures uniform distribution and neutralizes outliers
    return RANK(raw_signal)