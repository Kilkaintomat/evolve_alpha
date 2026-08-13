from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Momentum: Volume conviction adjusted trend capture
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Reversal: 5-day reversal conditioned on microstructure friction
    # Use Amihud relative to 5-day mean to capture acute liquidity dry-ups
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = amihud / (TS_MEAN(amihud, 5) + 1e-9)
    reversal = -RANK(ret.rolling(5).sum()) * (1.0 / (1.0 + RANK(liq_shock)))

    # 3. Volatility Gate: Parkinson range-based scaling
    # Dampens the signal in high-volatility regimes where mean reversion is less reliable
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 4. Microstructure: Intraday gap mean reversion
    overnight_norm = (open_p / close_prev - 1.0) - (open_p / close_prev - 1.0).rolling(20).mean()
    gap_reversion = -RANK(overnight_norm)
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 5. Synthesis: Blended alpha components
    # Weighting prioritizes microstructure-liquidity interplay and volatility-dampened momentum
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(reversal * vol_gate) + 0.2 * ZSCORE(gap_reversion) + 0.2 * ZSCORE(pressure))

    # 6. Smoothing: 20-day decay window for turnover control
    # Reduced the window from 50 to 20 to improve signal responsiveness while maintaining persistence
    return RANK(DECAYLINEAR(raw_signal, 20))