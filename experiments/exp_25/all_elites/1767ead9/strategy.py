from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN, ZSCORE, EMA, REGBETA
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Neutralize price input by sector to isolate idiosyncratic movement
    mix = c * 0.6 + o * 0.4
    t1 = DELTA(INDNEUTRALIZE(mix, sec), 1)

    # 2. Capture price-volume interplay using correlation of ranked inputs
    # Using 14-day window for responsiveness, then scaling for stability
    t2 = TS_CORR(TS_RANK(vw, 4), TS_RANK(TS_MEAN(val, 150), 10), 14)

    # 3. Create a continuous signal differential instead of boolean logic
    # Volatility normalization ensures stable cross-sectional dispersion
    raw_signal = ZSCORE(t1) - ZSCORE(t2)

    # 4. Integrate macro-regime conditioning via USDRUB sensitivity
    # This filters the signal based on the asset's macro-beta
    macro_sens = REGBETA(raw_signal, usdrub, 60)
    conditioned_signal = raw_signal * macro_sens

    # 5. Apply EMA smoothing to reduce turnover and align with target decay horizon
    # A 30-day window balances responsiveness with structural stability
    smoothed = EMA(conditioned_signal, 30)

    # 6. Return the final cross-sectional rank
    return RANK(smoothed)