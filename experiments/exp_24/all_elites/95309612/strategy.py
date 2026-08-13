from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume inputs
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Beta-neutralization with a 60-bar window to reduce estimation noise
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Standardizing liquidity using relative turnover to isolate idiosyncratic impact
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Parkinson vol-of-vol dampener using RANK to stabilize regimes
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using RANK to ensure input to sigmoid is bounded in [0, 1] for stable scaling
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5 - 2.5))

    # 4. Dividend yield anchor for fundamental diversification
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 5. Combined alpha signal
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive smoothing with DECAYLINEAR(80) to reduce signal churn
    # 80-bar window provides a more stable information decay for long-only books
    smoothed_trend = DECAYLINEAR(combined_signal, 80)

    # Final cross-sectional rank
    return RANK(smoothed_trend)