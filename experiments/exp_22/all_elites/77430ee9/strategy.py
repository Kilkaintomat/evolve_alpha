from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
    # RSQUARE_T captures the quality of the price trend over 30 days
    linearity = RSQUARE_T(c, 30)
    
    # Abnormal volume detected by relative turnover ratio (60d window)
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = RANK(turnover_ratio)
    
    # 2. Volatility-Normalization: Risk-adjusted trend strength
    # Penalize high-volatility trends using 20d standard deviation of returns
    vol_norm = TS_STD(r, 20)
    
    # 3. Macro Regime Gate: Trend-following only operates during low-vol FX regimes
    # Using USDRUB 20d return to isolate domestic idiosyncratic trends
    macro_gate = RANK(usd / usd.shift(20) - 1.0)
    
    # Combine linearity with volume confirmation and macro trend filter
    raw_signal = (linearity * vol_weight * (1.0 - macro_gate.abs())) / (vol_norm + 1e-9)
    
    # 4. Dynamic Refresh: 21-day mean reversion to mitigate signal staleness
    # Using longer window (21d) to reduce turnover compared to 5d reversal
    rev = np.tanh(r.rolling(21).sum())
    
    # 5. Composite signal construction
    # Balancing trend-following with a dampened reversal component
    final_signal = RANK(raw_signal) - 0.3 * RANK(rev)
    
    # Final cross-sectional ranking
    return RANK(final_signal)