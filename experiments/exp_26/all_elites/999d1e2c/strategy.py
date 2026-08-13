from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, TS_MEAN, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core primitives for alpha construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Volume-Weighted Price Flow: Captures conviction in price moves
    # Scales return by abnormal volume relative to a 60-bar baseline
    abnormal_vol = v / (TS_MEAN(v, 60) + 1e-9)
    vw_ret = ret * abnormal_vol
    
    # 2. Microstructure: Intraday trend correlation with volume
    # Identifies liquidity flow persistence; using RANK to standardize contribution
    intraday = np.log(c / (o + 1e-9))
    conviction = CORR(ret, v, 60)
    signal_a = RANK(intraday * conviction)
    
    # 3. Momentum Component: Rank-normalized volume-weighted return
    # Using SIGNEDPOWER to prevent outlier dominance and focus on trend conviction
    signal_b = RANK(SIGNEDPOWER(EMA(vw_ret, 20), 0.5))
    
    # 4. Composite Construction: Equally weighted ranked components
    # Summation of ranks prevents any single component's scale from dominating
    raw_signal = signal_a + signal_b
    
    # 5. Signal Smoothing: Rank-based decay to preserve ordinal stability
    # RANKing the smoothed signal reduces volatility-induced churn vs direct EMA smoothing
    smoothed_signal = RANK(EMA(raw_signal, 60))

    # 6. Beta-Neutralization: Remove market beta component to isolate alpha
    # Using 60-day lag-adjusted rolling regression
    beta = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta.shift(1) * mkt)

    # Final cross-sectional standardization for stable ranking
    return ZSCORE(neutral_signal)