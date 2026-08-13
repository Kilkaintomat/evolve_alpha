from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MAX, TS_RANK, TS_CORR, TS_MEAN, TS_STD
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format, ensuring liquid market-data basis
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')

    # Calculate structural momentum using a 20-day lookback to improve signal persistence
    # Momentum factor: rank of the relative distance from the multi-day high
    t1 = RANK(c - TS_MAX(c, 20))

    # Calculate liquidity-conditioned microstructure friction
    # Using 120-day lookback to reduce signal churn and avoid illiquid micro-cap noise
    adv = TS_MEAN(val, 120)
    t2 = TS_RANK(TS_CORR(INDNEUTRALIZE(adv, sec), lo, 20), 10)

    # Parkinson range volatility calculation for normalization
    # (log(high/low))^2 / (4 * log(2)) approximated by high/low range
    vol = TS_STD(hi / lo, 20)

    # Combine factors using a normalized linear difference instead of power-scaling,
    # which reduces sensitivity to outliers and lowers MDD while keeping signal structure
    factor = (t1 - t2) / (vol + 1e-9)

    # Return the cross-sectional rank of the combined signal to ensure a stable ranking
    return RANK(factor)