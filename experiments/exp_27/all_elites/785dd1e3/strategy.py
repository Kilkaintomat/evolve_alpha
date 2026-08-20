from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity filtering
    # High-Low ratio is a robust indicator of intraday transaction costs.
    hl_ratio = (np.log(high / low + 1e-9) ** 2)
    spread_proxy = hl_ratio.rolling(20).mean()

    # 2. Overnight Gap Reversal: Focus on asymmetry in gap behaviour
    # Overnight returns are often mean-reverting due to overnight risk premia.
    gap = (open_p - close.shift(1)) / close.shift(1)
    gap_reversal = -1 * gap

    # 3. Lead-Lag Diffusion: Market-to-Stock Beta interaction
    # Captures how market-wide information diffuses into individual stocks.
    beta = REGBETA(ret, mkt_ret, 250)
    lead_lag = beta * mkt_ret.shift(1)

    # 4. Composite signal construction
    # combine gap reversals and lead-lag, penalized by illiquidity spread proxy.
    raw_signal = (gap_reversal + lead_lag) / (spread_proxy + 1e-4)

    # 5. Temporal smoothing: faster decay window (20 bars) to capture microstructure edges
    # Faster adaptation is required to avoid the decay turnover penalty.
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 6. Final cross-sectional normalization for the Beta-Neutral Book
    # Rank and ZSCORE ensure the signal is centred and scaled correctly.
    return ZSCORE(RANK(smoothed))