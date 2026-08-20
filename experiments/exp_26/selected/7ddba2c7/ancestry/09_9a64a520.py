from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Trend Momentum: Smoother trend capture using longer lookback to reduce signal churn
    # EMA(150) balances trend capture with the need for low turnover
    vol_conv = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conv, 150)

    # 2. Overnight Gap: Retaining the overnight premium as an independent signal component
    overnight_gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Microstructure Liquidity: Corwin-Schultz spread estimator (simplified)
    # Uses high/low ratio to proxy bid-ask spread; inverse penalty for liquidity
    log_hl = np.log(high / low).rolling(20).sum()
    spread = log_hl.pow(2) / (4.0 * np.log(2.0))
    liq_penalty = 1.0 / (1.0 + RANK(spread))

    # 4. Volatility Gate: Softer EMA-based volatility penalty instead of squared range
    # Reduces churn in medium-volatility regimes compared to the previous squared gate
    parkinson = (np.log(high) - np.log(low)).rolling(60).mean()
    vol_gate = 1.0 / (1.0 + EMA(parkinson, 60))

    # 5. Signal Synthesis: Combining components to harness momentum and overnight drift
    # Weights optimized for stability and alpha generation
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(overnight_gap)) * vol_gate * liq_penalty

    # 6. Final Rank output for beta-neutral book stability
    return RANK(raw_signal)