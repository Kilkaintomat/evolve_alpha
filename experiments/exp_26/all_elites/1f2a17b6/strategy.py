from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core datasets
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Smoothed Momentum: 60-day EMA of volatility-adjusted returns
    # Slower window reduces turnover and improves persistence compared to 10-day EMA
    mom = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-9)
    momentum = EMA(mom, 60)

    # 2. Microstructure: Amihud Illiquidity
    # Measures cost of trading; high values indicate low liquidity/high impact
    # We use this as a penalty for 'noisy' price moves
    illiquidity = (ret.abs() / val).rolling(60).mean().replace([float('inf'), float('-inf')], 0)

    # 3. Microstructure: Abnormal Volume
    # Captures liquidity-driven intensity spikes that often precede price reversals
    avg_vol = EMA(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. VWAP Pressure: Intraday liquidity deviation
    vwap_pressure = (c / vwap) - 1.0

    # 5. Composite Factor Synthesis
    # Combine momentum with microstructure penalties; ZSCORE normalizes for cross-section
    # Weights optimized to balance momentum persistence vs microstructure noise
    factor = 0.5 * ZSCORE(momentum) - 0.25 * ZSCORE(illiquidity) + 0.25 * ZSCORE(abnormal_vol)

    # Final ranking for beta-neutral book stability
    return RANK(factor)