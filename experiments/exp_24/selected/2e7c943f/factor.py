from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    # Using adj_close for return calculations and open/close for gap signals.
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    # Using volume / shares outstanding (turnover ratio) for liquidity normalization
    turnover_ratio = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Faster Beta-Neutralization (63-day window)
    # Shorter window captures dynamic regime shifts in market sensitivity.
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-Adjusted Momentum
    # Using relative turnover ratio instead of raw value for better scaling.
    amihud_score = idiosyncratic_ret / (turnover_ratio + 1e-9)

    # 3. Overnight Information Component
    # Captures gap-based alpha that momentum signals often ignore.
    gap = np.log(o / (prev_c + 1e-9))

    # 4. Hybrid Alpha Construction
    # Combine the residual momentum with the overnight gap signal.
    # Using decaylinear to ensure recent information dominates.
    combined = DECAYLINEAR(amihud_score + 0.5 * gap, 60)

    # 5. Final Ranking
    # Transform into cross-sectional ranks for long-only book participation.
    return RANK(combined)