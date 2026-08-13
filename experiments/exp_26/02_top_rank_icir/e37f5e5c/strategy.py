from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Intraday vs Overnight decomposition
    # Capture different behavioral responses to news vs session-long momentum
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    # Standardized trend persistence to measure institutional accumulation
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Microstructure: Parkinson-Vol scale
    # Identify periods of intraday exhaustion or stress using range volatility
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 4. Liquidity: Amihud shock
    # Measure liquidity risk to better manage the beta-neutral book short leg
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 5. Synthesis: Blended Alpha
    # Combine components with ZSCORE to ensure balanced weightings
    # Use vol_gate to dampen signal in high-volatility, low-quality regimes
    raw_signal = (0.3 * ZSCORE(trend) + 0.2 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.3 * ZSCORE(liq_shock)) * vol_gate

    # 6. Smoothing: EMA(20) to reduce signal churn and turnover penalty
    # Balancing information decay and institutional fee costs
    return RANK(EMA(raw_signal, 20))