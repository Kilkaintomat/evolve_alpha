from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, EMA, ZSCORE, SCALE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Relative volume as a proxy for liquidity intensity
    adv60 = TS_MEAN(val, 60)
    rel_vol = v / (adv60 / c)
    
    # Interaction: correlation of price returns with market returns conditioned by relative volume
    # This captures how stocks respond to market movements as a function of liquidity
    ret = c.pct_change()
    p_mkt_corr = TS_CORR(ret, mkt, 20)
    
    # Combining metrics into a continuous signal
    # We use ZSCORE to ensure individual components are cross-sectionally comparable
    raw_signal = ZSCORE(p_mkt_corr) * ZSCORE(RANK(rel_vol))
    
    # Apply EMA to dampen signal volatility and reduce turnover
    # 10-day decay horizon balances responsiveness with churn reduction
    smoothed_factor = EMA(raw_signal, 10)
    
    # Final ranking for stable cross-sectional performance
    return RANK(smoothed_factor)