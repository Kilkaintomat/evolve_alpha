from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close_price = panel['close'].unstack('secid')

    # 1. Amihud Illiquidity proxy: |return| / ruble_turnover
    # This captures microstructure friction (higher values = less liquid)
    amihud = np.abs(ret) / (val + 1e-9)
    avg_amihud = amihud.rolling(20).mean()

    # 2. Short-term reversal (1-5 day window)
    # We look for stocks that have deviated sharply and are now mean-reverting
    st_reversal = -1.0 * (c.pct_change(5))

    # 3. Liquidity-conditioned reversal
    # We adjust the reversal by the Amihud proxy to penalize illiquid names that
    # might be experiencing artificial price noise rather than true mean reversion
    # Using ZSCORE within the interaction to maintain stability
    inv_liquidity = 1.0 / (avg_amihud + 1e-9)
    base_signal = st_reversal * ZSCORE(inv_liquidity)

    # 4. Decay and smoothing: Reducing window to 10 days to match information horizon
    # A shorter window captures the short-term microstructure alpha better than 60d
    smoothed_signal = DECAYLINEAR(base_signal, 10)

    # Final cross-sectional rank for market neutrality and distribution stability
    return RANK(smoothed_signal)