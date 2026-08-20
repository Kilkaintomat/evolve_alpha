from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, TS_MEAN, SIGN, DELTA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and flow data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Amihud illiquidity proxy (price impact per unit of volume)
    # High illiquidity often highlights significant, persistent price moves
    illiquidity = (ret.abs() / (v + 1e-6)).rolling(20).mean()

    # 2. Abnormal Volume: filter for high-conviction participation
    # Signals on higher volume are generally more meaningful/persistent
    abnormal_vol = vol / (EMA(vol, 60) + 1e-6)

    # 3. Overnight Gap Alpha: capture informational gaps separated from daytime noise
    # Overnight drift often represents institutional re-positioning
    gap = (o / SHIFT(c, 1)) - 1

    # 4. Multi-horizon momentum to capture different decay stages
    m20 = (c / SHIFT(c, 20)) - 1
    m60 = (c / SHIFT(c, 60)) - 1
    momentum_blend = (0.6 * m60) + (0.4 * m20)

    # 5. Combine signals: Momentum modulated by microstructure and flow information
    # Interaction terms help isolate the signal quality and dampen noisy regimes
    # We use abnormal_vol to scale the gap and momentum to favor high-activity names
    raw_alpha = (momentum_blend * abnormal_vol) + (gap * 0.5) / (illiquidity + 1e-9)

    # 6. Smoothing: 40-day EMA to reduce turnover and align with structural persistence
    # This reduces signal churn (improving factor_autocorr_raw)
    smoothed = EMA(raw_alpha, span=40)

    # 7. Final cross-sectional normalization
    # ZSCORE ensures robust relative ranking as required for beta-neutral books
    return ZSCORE(smoothed)