from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Amihud Illiquidity: Price impact per unit of ruble turnover
    # Captures microstructure friction, a more stable signal than intraday ranges
    amihud = (ret.abs() / (val + 1e-6))
    amihud_cs = amihud.sub(amihud.mean(axis=1), axis=0)

    # 2. Beta Residualization: Isolate idiosyncratic component
    # Using 60-bar window for better regime adaptation than 250-bar
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta.shift(1) * mkt)

    # 3. Macro conditioning: USDRUB sensitivity
    # Decorrelates from pure domestic market momentum by capturing FX beta
    macro_beta = CORR(ret, usdrub, 60)

    # 4. Composite signal construction
    # Combining illiquidity, idiosyncratic residual, and macro beta interaction
    # Multiplicative interaction forces conviction into specific liquidity regimes
    raw_signal = (-RANK(amihud_cs)) * RANK(resid) * (1 + RANK(macro_beta))

    # 5. Temporal Smoothing: 60-bar DECAYLINEAR
    # Significant increase in smoothing window to drastically reduce signal churn/turnover
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final ranking for beta-neutral projection
    # ZSCORE of RANK effectively normalizes cross-section for book building
    return ZSCORE(RANK(smoothed))