from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the cross-section
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Stable Residual momentum (126d window)
    # Beta-neutral trend reduces market sensitivity; 126d is a balance between speed and stability
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9)

    # 2. Continuous Macro-Tilt
    # ZSCORE of USD returns provides a smooth scalar that modulates the momentum signal based on FX regime
    usd_ret = (usdrub / usdrub.shift(1)) - 1.0
    macro_bias = ZSCORE(EMA(usd_ret, 60))
    trend_macro = trend * macro_bias

    # 3. Corwin-Schultz Liquidity Spread
    # Uses the high-low price ratio to infer liquidity constraints; robust to volume noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    liq_spread = EMA(hl_ratio, 20)

    # 4. Composite construction
    # Combining trend and liquidity metrics to balance alpha generation and cost-reduction
    raw_signal = (0.7 * trend_macro - 0.3 * liq_spread)

    # 5. Volatility normalization using robust ZSCORE
    # Neutralizes cross-sectional outliers for more reliable ranking
    final_signal = ZSCORE(raw_signal)

    # Return the cross-sectional ranking per bar
    return RANK(final_signal)