from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR for structural persistence
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Overnight Gap: Capture overnight information diffusion (Open/Close)
    # Using gap vs yesterday close helps identify overnight alpha opportunities
    overnight_gap = (open_p / close_prev) - 1.0

    # 3. Relative Amihud: Liquidity shocks to identify cost-change regimes
    # Deviation from 60-day mean captures unexpected illiquidity spikes
    amihud = (ret.abs() / (value + 1e-9))
    rel_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)

    # 4. Microstructure: Close-to-VWAP divergence captures intraday pressure
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine momentum, gap, and liquidity pressure
    # ZSCORE standardizes components to keep the sum cross-sectionally balanced
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(overnight_gap) - 0.2 * ZSCORE(rel_amihud) - 0.2 * ZSCORE(micro_reversion))

    # 6. Rank buffering: Use shallow EMA to stabilize ranking without losing signal lead-time
    # Rank stabilizes the output and improves the beta-neutral execution book performance
    return RANK(EMA(raw_signal, 3))