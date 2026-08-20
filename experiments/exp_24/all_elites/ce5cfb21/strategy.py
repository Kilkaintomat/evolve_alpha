from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, ZSCORE, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day window)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Dynamic Volatility-regime switch (Parkinson range percentile ranking)
    parkinson = np.log((h / (l + 1e-9)).clip(1, 10))**2
    pk_mean = parkinson.rolling(252).mean() + 1e-9
    pk_std = parkinson.rolling(252).std() + 1e-9
    vol_dampener = 1.0 - (RANK(parkinson) - 0.5) * 2.0 # Dampen in high-vol regimes

    # 4. Dividend yield ranking (Cross-sectional approach)
    div_rank = RANK(dy)

    # 5. Trend quality filter using RSQUARE_T
    trend_quality = RSQUARE_T(c, 60)

    # 6. Signal Synthesis
    # Combined refined factors for path quality, liquidity momentum, and yield
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * div_rank) * trend_quality

    # Final cross-sectional rank for orderly long-only participation
    return RANK(combined_signal)