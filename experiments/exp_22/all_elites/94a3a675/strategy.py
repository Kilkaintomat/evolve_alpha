from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residualize returns to strip out market beta, isolating idiosyncratic alpha
    # Beta estimated on 250-bar window as per standard practice
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Institutional conviction: abnormal volume relative to 60-day moving average
    # Captured as a ZSCORE to ensure tail robustness across liquidity regimes
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = ZSCORE(v / vol_ma.replace(0.0, np.nan))

    # 3. Microstructure range indicator: Parkinson-like range volatility
    # Measures intraday price pressure; normalized by ZSCORE to penalize extreme noise
    range_vol = ZSCORE(np.log(h / l))

    # 4. Integrate idiosyncratic momentum with institutional conviction
    # Combining residual returns with abnormal volume and range dynamics provides a multi-factor signal
    # that targets idiosyncratic trend persistence filtered by institutional liquidity.
    raw_signal = RANK(DECAYLINEAR(res_ret, 20)) * abnormal_vol / (range_vol.abs() + 1e-9)

    # 5. Apply final temporal smoothing
    # DECAYLINEAR(20) balances information retention with churn reduction
    return DECAYLINEAR(raw_signal, 20)