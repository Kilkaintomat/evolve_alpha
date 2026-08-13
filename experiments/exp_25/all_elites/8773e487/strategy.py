from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core pricing and market data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    ret = panel['ret'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Overnight Drift: captures gap behavior distinct from intraday trends
    # Using log-gap prevents extreme values and is standard for microstructure alpha
    overnight_drift = np.log(o / c_prev)

    # 2. Idiosyncratic Alpha: Beta-neutral residual return
    # Using 60-bar beta estimation is sufficient for MOEX dynamics
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 3. Liquidity weighting: Condition the alpha signal on relative turnover
    # High relative turnover often highlights the conviction behind a price move
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    conditioned_alpha = ZSCORE(res_ret) * rel_vol

    # 4. Integrate signals and apply faster smoothing to reduce autocorrelation
    # Reducing DECAYLINEAR window from 60 to 20 increases signal sensitivity
    raw_alpha = ZSCORE(conditioned_alpha) + 0.5 * ZSCORE(overnight_drift)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 20)

    # Final cross-sectional rank for long-only book construction
    return RANK(smoothed_alpha)