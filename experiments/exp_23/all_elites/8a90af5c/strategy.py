from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Use 252-bar DECAYLINEAR for persistence and low churn
    # This stabilizes the rank signature compared to the EMA/higher-turnover variants
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Overnight Gap: Use sign-based indicator to robustly capture directional drift
    # Binary logic filters noise and ensures only clear overnight signals pass through
    gap = np.sign(open_p / close.shift(1) - 1.0)

    # 3. Amihud Liquidity: 60-day median measure for stable cross-sectional tilts
    # Longer horizon prevents reactive turnover to transient microstructure friction
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-amihud.rolling(60).median())

    # 4. Integrate signal components: Momentum-gap interaction filtered by liquidity
    # Using additive cross-sectional ranking to reduce style correlation with pure momentum
    raw_signal = (momentum + 0.5 * gap) * liq_adj

    # 5. Final cross-sectional normalization for a stable ranking
    # ZSCORE ensures the output is robust to scale changes across assets
    return ZSCORE(raw_signal)