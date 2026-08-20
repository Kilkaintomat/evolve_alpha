from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN, TS_STD, DECAYLINEAR
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data aligned by (begin, secid)
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Sector-neutralized price momentum component
    # Using a 0.6/0.4 blend as a structural anchor
    mix = c * 0.6 + o * 0.4
    neut = INDNEUTRALIZE(mix, sec)
    # Increase window to 22 for monthly trend capture
    t1 = RANK(DELTA(neut, 22))

    # Volume-price interaction component
    # Using 22-day window to reduce noise and churn
    adv = TS_MEAN(val, 22)
    t2 = RANK(TS_CORR(TS_RANK(vw, 22), TS_RANK(adv, 22), 22))

    # Use continuous difference instead of boolean thresholding to improve RankIC stability
    raw_signal = t1 - t2

    # Normalize by volatility to improve risk-adjusted execution consistency
    # Dividing by 22-day trailing std of returns
    vol_scale = TS_STD(ret, 22).replace(0.0, np.nan)
    final_signal = raw_signal / vol_scale

    # Apply DECAYLINEAR to further smooth the signal and reduce daily turnover churn
    return DECAYLINEAR(final_signal, 5)