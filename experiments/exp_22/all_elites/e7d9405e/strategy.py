from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN, DECAYLINEAR, ZSCORE
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw components from the panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    # Use a weighted blend of prices, optimized for momentum capture
    mix = c * 0.607 + o * 0.393
    # Neutralize at sector level to focus on idiosyncratic price momentum
    t1 = RANK(ZSCORE(DELTA(INDNEUTRALIZE(mix, sec), 1)))
    # Capture cross-sectional liquidity and volume pressure using correlation
    liquidity_pressure = TS_CORR(TS_RANK(vw, 3), TS_RANK(TS_MEAN(val, 150), 9), 14)
    t2 = RANK(liquidity_pressure)
    # Compute a continuous differential instead of a hard boolean mask
    # This reduces signal noise and improves stability in long-only sizing
    raw_signal = t1 - t2
    # Apply exponential decay smoothing to the signal to reduce churn
    # This target-shifts the signal towards a 22-day decay horizon
    smoothed_signal = DECAYLINEAR(raw_signal, 22)
    # Return the finalized, cross-sectionally ranked signal
    return RANK(smoothed_signal)