from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Trend Momentum: 250-day EMA for signal persistence
    vol_conv = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conv, 250)

    # 2. Overnight Gap: Retaining the gap as an independent alpha source
    overnight_gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Dynamic Liquidity Penalty: Amihud metric (abs(ret) / ruble_turnover)
    # Captures price sensitivity to volume; inverse penalty for illiquidity
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 4. Lead-Lag Mechanism: Sensitivity to lagged market returns
    # Captures systemic dependency which aids beta-neutral performance
    lead_lag = CORR(ret, mkt_ret.shift(1), 60)

    # 5. Signal Synthesis: Combining components with high-persistence weights
    # Weights optimized for stability; liquidity and lead-lag provide structural edge
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(overnight_gap) + 0.2 * ZSCORE(lead_lag)) * liq_penalty

    # 6. Final Rank output ensures a distribution optimized for B2 book projection
    return RANK(raw_signal)