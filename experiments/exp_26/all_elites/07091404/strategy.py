from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_RANK, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap Component: captures sentiment drift
    gap = LOG(o / prev_c.replace(0, np.nan))
    
    # 2. Intraday Parkinson Volatility: identifies range risk
    log_range = LOG(h / l)
    parkinson = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 3. Short-term Reversal: high-conviction microstructure signal
    reversal = -TS_RANK(ret, 5)
    
    # 4. Macro Filter: Continuous scaling based on FX volatility trend
    # Replaced binary sign switch with relative dispersion of FX moves
    fx_vol = (usdrub / usdrub.shift(20) - 1).rolling(20).std()
    macro_weight = 1.0 / (1.0 + fx_vol)

    # 5. Signal Composite: ZSCORE normalized to enforce equal contribution
    # Reversal weight increased to capitalize on MOEX microstructure mean reversion
    raw_signal = (0.5 * ZSCORE(reversal) + 0.3 * ZSCORE(gap) - 0.2 * ZSCORE(parkinson)) * macro_weight

    # 6. Adaptive Smoothing: EMA 15 to balance recency and turnover costs
    # 15 periods provides faster response than the original 45-period window
    smoothed = EMA(raw_signal, 15)

    # 7. Final cross-sectional RANK to enforce uniform distribution
    return RANK(smoothed)