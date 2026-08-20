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

    # 1. Microstructure Signal: Intraday Trend
    # Capture intraday price movement correlation with volume to detect institutional flow
    intraday = np.log((c / o).replace(0, np.nan))
    conviction = CORR(ret, v, 20)
    raw_mom = intraday * conviction

    # 2. Amihud Liquidity Impact
    # Use median absolute return divided by turnover value to penalize illiquid/high-impact stocks
    illiquidity = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_adj = 1.0 / (1.0 + RANK(illiquidity))

    # 3. Composite Signal Construction
    # Multiply momentum with liquidity confidence to prioritize high-conviction, liquid names
    raw_signal = raw_mom * liq_adj
    
    # 4. Signal Smoothing: Extended window to drastically reduce signal turnover
    # Using EMA(252) to match the 10x annual turnover objective
    smoothed_signal = EMA(raw_signal, 252)

    # 5. Beta-Neutralization: Remove market beta component to isolate idiosyncratic alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Dampen the factor intensity during periods of high market instability
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional standardization for stable ranking
    return ZSCORE(final_signal)