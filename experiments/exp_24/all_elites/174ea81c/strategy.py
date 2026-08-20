from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional calculation
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = panel['close'].shift(1).unstack('secid')

    # 1. Residual Performance: Beta-neutralization using 63-day window for stability
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity Risk: Explicit Amihud penalty
    # Higher absolute return per unit of volume indicates illiquidity/market impact
    amihud = abs(res_ret) / (val + 1e-9)
    liq_penalty = 1.0 - RANK(amihud)

    # 3. Overnight Mean Reversion: Gap reversal
    # Gap defined by log change from close to open; mean-reverting signal
    gap = np.log(o / (cp + 1e-9))
    gap_rev = 1.0 - RANK(gap)

    # 4. Trend Quality: Robust consistency measure
    trend_qual = RSQUARE_T(ret, 60)

    # 5. Binary Regime Filter: Market momentum trigger
    # Avoids linear noise amplification during low-volatility/sideways periods
    mkt_fast = EMA(mkt_ret, 60)
    mkt_slow = EMA(mkt_ret, 252)
    regime = (mkt_fast > mkt_slow).astype(float)

    # 6. Signal Synthesis: Combining alpha components
    # Weighted sum targets liquidity, gap reversal, and residual momentum
    alpha = (0.4 * RANK(res_ret) + 0.3 * liq_penalty + 0.3 * gap_rev) * trend_qual

    # 7. Final Smoothing: Temporal decay to stabilize turnover
    # Using EMA as a stable anchor for the final rank
    final_signal = EMA(alpha * regime, 40)

    return RANK(final_signal)