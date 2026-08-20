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
    # Use asymmetric weighting to capture overnight news diffusion (0.6 vs 0.4)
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
    # Apply asymmetric weighting to overnight/intraday return components (0.6/0.4)
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.2 * ZSCORE(liq_shock)) * vol_gate

    # 6. Smoothing: EMA(10) to improve signal agility vs turnover penalty
    # Reducing window from 20 to 10 to capture faster microstructure opportunities
    return RANK(EMA(raw_signal, 10))