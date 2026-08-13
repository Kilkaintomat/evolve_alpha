from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Decomposition: Overnight vs Intraday for behavioral isolation
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    # Captured to measure institutional persistence
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Volume-Conditioned Reversal: Interaction between intraday moves and volume spikes
    # Detects exhaustion when price moves correlate with extreme relative volume
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    volume_shock = (rel_vol > 1.5).astype(float)
    reversal = -intraday * volume_shock

    # 4. Parkinson-Vol Scale for idiosyncratic risk dampening
    # Used to gate the reversal signal during high-stress periods
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Liquidity: Amihud shock (relative liquidity dry-up measure)
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 6. Synthesis: Blended Alpha with non-linear reversal component
    # Dampened by vol_gate to maintain risk-adjusted reliability in tail states
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(reversal) + 0.2 * ZSCORE(overnight) + 0.2 * ZSCORE(liq_shock)) * vol_gate

    # 7. Smoothing: EMA(10) to improve responsiveness and capture faster microstructure alpha
    # Increased turnover is expected and justified by higher RankIC target
    return RANK(EMA(raw_signal, 10))