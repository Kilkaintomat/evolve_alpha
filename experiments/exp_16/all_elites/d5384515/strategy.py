from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return (beta-neutral) using 63-bar lookback for faster adaptation.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Volume-weighted consistency: Scale returns by relative volume trend.
    vol_ma = EMA(vol, 63)
    vol_weight = vol / (vol_ma + 1e-12)
    
    # 3. Trend conviction filter: ratio of rolling slope to standard deviation.
    trend_conviction = SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12)
    
    # 4. Amihud illiquidity measure: penalize stocks where price moves require too much value.
    # High values indicate illiquidity, which we want to avoid.
    amihud = abs(ret) / (val + 1e-12)
    
    # 5. Additive ranking blend: normalize individual components to [0, 1] range via RANK.
    # Additive blending reduces sensitivity to extreme outliers compared to multiplication.
    rank_resid = RANK(resid_ret)
    rank_vol = RANK(vol_weight)
    rank_trend = RANK(trend_conviction)
    rank_liq = RANK(amihud)
    
    # Factor calculation: reward return, volume, and trend; penalize illiquidity.
    raw_signal = rank_resid + rank_vol + rank_trend - rank_liq
    
    # 6. Smooth with 63-bar EMA to maintain rank autocorrelation and stability.
    smoothed_signal = EMA(raw_signal, 63)
    
    # 7. Final cross-sectional RANK to ensure uniform distribution for top-10 book.
    return RANK(smoothed_signal)