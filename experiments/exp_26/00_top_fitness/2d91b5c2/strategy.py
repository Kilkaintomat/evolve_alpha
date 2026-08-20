from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for daily cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Decompose overnight gap vs intraday drift
    # Overnight gap captures information diffusion; intraday drift captures mean-reversion
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 40-day decay window with volume-adjusted return for stability
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 3. Liquidity Gate: Amihud shock transformation
    # Identifies liquidity-stressed periods to prevent over-allocation in illiquid names
    amihud = ret.abs() / (vol + 1e-9)
    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liquidity_gate = 1.0 / (1.0 + RANK(norm_amihud))

    # 4. Volatility Scaling: Inverse volatility target to suppress noisy regimes
    # Uses range-based volatility from Parkinson proxy
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Synthesis: Balanced weighting of momentum (0.4) and microstructure (0.3/0.3)
    # Blends overnight/intraday signals to improve signal recency and Martin ratio consistency
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * liquidity_gate * vol_gate

    # 6. Smoothing: 25-day EMA to balance information decay and turnover regularizer impact
    return RANK(EMA(raw_signal, 25))