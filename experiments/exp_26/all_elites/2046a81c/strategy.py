from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vector operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure Signal: Intraday Trend
    # Capture intraday price movement correlation with volume
    intraday = np.log(c / o)
    conviction = CORR(ret, v, 60)
    raw_mom = intraday * conviction

    # 2. Corwin-Schultz spread estimator (daily version)
    # Captures liquidity frictions using high-low relationships for better robustness than Amihud
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    # Invert to define a liquidity proxy that rewards more liquid names
    liq_adj = 1.0 / (1.0 + RANK(spread.clip(0.01, 0.5)))

    # 3. Composite Signal Construction
    # Multiply momentum with liquidity confidence
    raw_signal = raw_mom * liq_adj
    
    # 4. Signal Smoothing: Extended window to reduce signal turnover.
    # Using EMA(120) as a baseline to suppress high-frequency noise
    smoothed_signal = EMA(raw_signal, 120)

    # 5. Beta-Neutralization: Remove market beta component to isolate alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Dampen the factor intensity during high market volatility windows to protect consistency
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional standardization for stable ranking
    return ZSCORE(final_signal)