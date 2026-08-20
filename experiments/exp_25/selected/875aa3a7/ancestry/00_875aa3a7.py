from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, TS_CORR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # Captures liquidity frictions more directly than raw volume
    spread = (np.log(h / l) ** 2) / (np.log(2) * 2)
    liq_friction = RANK(spread)

    # 2. Macro-Conditioning: Continuous USDRUB sensitivity
    # Use correlation to capture sensitivity rather than trend sign
    macro_regime = TS_CORR(ret, usdrub, 60)

    # 3. Idiosyncratic Alpha: Beta-residualized returns
    # Isolate alpha by removing market beta
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 4. Integrate signals via additive combination
    # Idiosyncratic alpha balanced by liquidity friction and macro sensitivity
    raw_alpha = ZSCORE(res_ret) - 0.5 * liq_friction + 0.5 * ZSCORE(macro_regime)

    # 5. Persistence Enforcement: Use 60-bar decay
    # Balance reactivity and stability; move away from extreme 120-bar persistence
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # Return final rank
    return RANK(smoothed_alpha)