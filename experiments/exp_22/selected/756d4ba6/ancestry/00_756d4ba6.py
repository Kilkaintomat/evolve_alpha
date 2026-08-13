from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Filter: Dampen signal intensity during high FX volatility regimes
    # USDRUB shifts often signal broader market stress; we use 20-day vol as a proxy.
    fx_log_ret = np.log(usdrub / usdrub.shift(1))
    fx_vol = EMA(fx_log_ret**2, 20).pow(0.5)
    macro_dampener = 1.0 / (1.0 + RANK(fx_vol))

    # 2. Path Quality: Distance to 252-day high instead of simple momentum sum
    # This captures trend strength and exhaustion more effectively than linear sums.
    trend_strength = (c / TS_MAX(c, 252)) - 1.0

    # 3. Enhanced Sentiment: Multiplicative interaction of gap and relative volume
    # Applying rank-based conviction filter to overnight price moves.
    gap = (o / prev_c) - 1.0
    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
    sentiment = RANK(gap) * RANK(rel_vol)

    # 4. Composite Signal Construction
    # Blending the macro-dampened trend and conviction-filtered sentiment
    raw_signal = (RANK(trend_strength) + sentiment) * macro_dampener

    # 5. Final smoothing: DECAYLINEAR(21) to balance responsiveness
    # The window is optimized to keep signal turnover sustainable while capturing alpha decay.
    return RANK(DECAYLINEAR(raw_signal, 21))