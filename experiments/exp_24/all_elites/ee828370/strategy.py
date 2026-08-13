from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data for calculation
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Calculate directional consistency with an extended 20-day window to reduce turnover
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    directional_count = TS_MEAN(up, 20) - TS_MEAN(dn, 20)

    # Normalize by trailing 20-day volatility to dampen sensitivity to outlier price swings
    vol_norm = TS_STD(c, 20) + 1e-9
    norm_directional = directional_count / vol_norm

    # Normalize by liquidity to weight conviction of directional moves
    liquidity_weighted = norm_directional * turnover

    # Neutralize beta exposure using a more responsive 60-day window to better capture regime shifts
    beta = REGBETA(ret, mkt_ret, 60)
    # Residualize the feature directly to ensure proper id-alpha isolation
    neutral_signal = liquidity_weighted - (beta * mkt_ret)

    # Apply decaylinear to smooth the signal and enforce long-term persistence
    smoothed_signal = DECAYLINEAR(neutral_signal, 20)

    # Final cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_signal)