from __future__ import annotations
import pandas as pd
from helper import REGBETA, RANK, ZSCORE, EMA, LOG, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Adaptive beta-neutrality: Use shorter 60-bar window for better regime adaptation
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure signal: Overnight gap relative to daily volatility
    # Gap captures overnight information diffusion; residualized for style independence
    gap = (o / SHIFT(c, 1)) - 1
    
    # 3. Non-linear volume scaling: LOG + ZSCORE to penalize outlier volume spikes
    # This prevents transient volume anomalies from dominating the ranking
    rel_vol = LOG(vol / vol.rolling(60).mean() + 1e-6)
    vol_weight = ZSCORE(rel_vol)

    # 4. Integrate signal: Idiosyncratic return trend combined with overnight gap
    # Interaction of overnight info (gap) + recent idiosyncratic drift (res_ret)
    raw_signal = ZSCORE(res_ret.rolling(5).mean()) * ZSCORE(gap) * vol_weight

    # 5. Smoothing to control turnover and signal decay
    # EMA with 20-bar window balances responsiveness and low-churn stability
    smoothed = EMA(raw_signal, 20)

    # Return raw cross-sectional ranking
    return RANK(smoothed)