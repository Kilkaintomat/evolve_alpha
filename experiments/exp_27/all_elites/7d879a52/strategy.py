from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid') + 1e-6

    # 1. Microstructure: Normalized Amihud liquidity (idiosyncratic impact)
    # Amihud measures price impact per unit volume.
    # Using a 60-day rolling mean to capture structural liquidity cost.
    amihud = np.abs(ret) / value
    amihud_60 = amihud.rolling(60).mean()

    # 2. Microstructure: Volatility-normalized overnight gap
    # Captures rebalancing dynamics relative to overnight risk.
    gap = (open_p / close.shift(1)) - 1
    gap_signal = gap / (gap.rolling(60).std() + 1e-9)

    # 3. Combine microstructure indicators into a raw anomaly signal
    # Interaction of cost and volatility-gap signifies liquidity-driven rebalancing pressure.
    raw_signal = amihud_60 * gap_signal

    # 4. Beta-neutralization (idiosyncratic signal isolation)
    # Ensure the factor is orthogonal to market beta to improve beta-neutral book performance.
    beta = REGBETA(raw_signal, mkt_ret, 60)
    neutral_signal = raw_signal - (beta * mkt_ret)

    # 5. Temporal smoothing (60-day DECAYLINEAR)
    # Longer decay horizon reduces turnover regularizer drag.
    smoothed = DECAYLINEAR(neutral_signal, 60)

    # 6. Final cross-sectional normalization for ranking
    # ZSCORE(RANK) ensures the factor is standard normal cross-sectionally.
    return ZSCORE(RANK(smoothed))