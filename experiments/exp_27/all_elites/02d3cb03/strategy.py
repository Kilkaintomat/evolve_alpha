from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity primitives from the panel
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid')
    # Calculate 60-bar cumulative turnover to identify liquidity trends
    adv60 = TS_MEAN(val, 60)
    # Calculate price momentum signal
    mom = (c / c.shift(20)) - 1
    # Calculate volume-price divergence: correlation between returns and turnover
    # This captures institutional flow where volume trends align with price direction
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    flow = CORR(ret, vol, 40)
    # Normalize and interact components into a singular, smoothed alpha factor
    # We use a 60-bar DECAYLINEAR to ensure signal persistence and lower turnover
    raw_alpha = (mom * flow) / (adv60 + 1e-9)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    # Final cross-sectional ranking provides the stable signal for the beta-neutral book
    return RANK(smoothed_alpha)