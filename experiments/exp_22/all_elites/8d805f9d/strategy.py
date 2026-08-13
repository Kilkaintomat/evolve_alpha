from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives; using unstack for cross-sectional alignment
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Raw Corwin-Schultz proxy (no smoothing to catch immediate friction)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(hl_ratio) # Raw rank captures daily spikes better than EMA

    # 2. Dynamic Volatility: Parkinson range stability normalized by 126d baseline
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 60-day window for higher stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect: Penalty for speculative bubbles (longer 40d window to reduce noise)
    lottery = RANK(TS_MAX(ret, 40))

    # 5. Vol-Volume Interaction: Style diversification with liquidity context
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal construction
    raw_signal = (0.3 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.4 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Macro-conditioned trigger: modulate exposure based on USDRUB 20-day trend
    macro_mod = np.sign(usdrub - usdrub.shift(20))
    macro_mod = macro_mod.replace(0, 1.0) # Handle flat cases
    final_signal = raw_signal * macro_mod

    # 8. Adaptive Ranking: Final rank produces the cross-sectional factor
    return RANK(final_signal)