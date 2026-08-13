from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, TS_STD, LOG, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vector operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: Intraday Trend
    # Use log returns to detect price movement intensity
    intraday = LOG((c / o).replace(0, np.nan))

    # 2. Parkinson Volatility: Measure trend conviction via intraday range
    # This filters out low-conviction, noisy movements
    log_range = LOG(h / l)
    parkinson_conviction = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 3. Amihud Liquidity Impact: Dynamic Z-Score of illiquidity
    # Isolating shocks in trading costs to filter impact-heavy names
    illiquidity = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_adj = -ZSCORE(illiquidity)

    # 4. Composite Signal Construction
    raw_signal = ZSCORE(intraday) + 0.5 * ZSCORE(parkinson_conviction) + liq_adj
    
    # 5. Signal Smoothing: Adaptive DECAYLINEAR to balance lag and turnover
    # Faster than 252 EMA to improve recency responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 6. Beta-Neutralization: Isolate idiosyncratic alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 7. Regime-Contingent Volatility Scaling
    # Normalize by trailing vol to keep signal intensity stable
    vol_gate = 1.0 / (TS_STD(neutral_signal, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional standardization
    return RANK(final_signal)