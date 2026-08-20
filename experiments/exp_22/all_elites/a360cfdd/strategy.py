from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_CORR, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract daily input features
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')

    # Use 20-day median Corwin-Schultz spread proxy to measure microstructure friction
    # Median is more robust than max for capturing persistent liquidity characteristics
    spread_ratio = (h / lo).rolling(window=20).median()
    
    # Normalize volume shocks using Z-score of log-volume for cross-sectional consistency
    # This allows comparing turnover behavior across stocks with different liquidity scales
    log_v = np.log(v + 1e-6)
    v_mu = TS_MEAN(log_v, 20)
    v_std = TS_STD(log_v, 20)
    abnormal_vol = (log_v - v_mu) / (v_std + 1e-9)

    # Capture intraday range relative to close to act as a liquidity-sensitive price momentum component
    intraday_range = (h - lo) / c

    # Combine microstructure friction with volume shocks and range-based momentum
    # Rank interaction provides a robust cross-sectional ordering
    raw_signal = TS_CORR(RANK(spread_ratio), RANK(abnormal_vol + RANK(intraday_range)), 20)

    # Apply 20-bar decay linear smoothing to reduce turnover and transaction costs
    # This balances the need for signal persistence with the requirement for low churn
    return DECAYLINEAR(raw_signal, 20)