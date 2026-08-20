from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_STD, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-section
    c = panel['close'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Trend Linearity: Multi-window decay of R-Squared trend signals
    # Combining 30d and 60d windows for longer information horizon
    trend_30 = RSQUARE_T(c, 30)
    trend_60 = RSQUARE_T(c, 60)
    composite_trend = 0.6 * trend_30 + 0.4 * trend_60

    # 2. Liquidity Weighting: Abnormal Turnover
    # Isolate trends fueled by high liquidity participation
    adv = TS_MEAN(vol, 60)
    abnormal_vol = (vol / adv.replace(0, 1e-9)) - 1.0
    liquidity_weight = RANK(abnormal_vol)

    # 3. Risk Normalization: Penalty for high volatility trends
    # Volatility normalization layer to improve Martin ratio
    vol_norm = TS_STD(ret, 20) + 1e-9
    
    # 4. Short-term Reversal: Refreshing the trend signal
    # Prevents signal stagnation found in high autocorrelation parents
    reversal = RANK(ret.rolling(5).mean())

    # 5. Composite Construction
    # Combining the trend, liquidity, and volatility factors
    raw_signal = (composite_trend * liquidity_weight) / (vol_norm * 1000.0) - (0.2 * reversal)

    # 6. Final Ranking: Aggregate into final alpha score
    # RANK ensures cross-sectional robustness
    return RANK(raw_signal)