from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate beta-residual returns to isolate idiosyncratic alpha
    # Use a 250-bar rolling window for robust beta estimation
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt

    # Momentum component: 10-bar smoothed residual return
    # Using EMA for smoothing to minimize signal turnover
    momentum = EMA(res_ret, 10)

    # Liquidity-adjusted tilt: weight momentum by relative turnover
    # This captures the 'liquidity-tilt' mechanism beneficial for execution efficiency
    adv = v.rolling(20).median()
    liquidity_tilt = v / (adv + 1e-9)

    # Overnight gap reversal: gap between close and open
    # Reversing this captures the short-term microstructure mean-reversion
    # Scale by volatility to focus on high-conviction intraday anomalies
    overnight_gap = (o / SHIFT(c, 1)) - 1
    gap_vol = overnight_gap.rolling(20).std()
    gap_signal = -1.0 * overnight_gap / (gap_vol + 1e-9)

    # Combine mechanisms using a dynamic weight
    # Momentum (residual) + Gap reversal (intraday)
    raw_alpha = (momentum * liquidity_tilt) + (0.5 * gap_signal)

    # Final smoothing to ensure signal stability and decay horizon improvement
    # Shorter window (15) improves agility compared to previous 60-bar smoothing
    smoothed_alpha = EMA(raw_alpha, 15)

    # Return ZSCORE to provide consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)