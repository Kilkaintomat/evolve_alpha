from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for per-security operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decompose returns into overnight and intraday components
    # Captures informational drift vs active session sentiment
    overnight_ret = (o / c.shift(1)) - 1.0
    intraday_ret = (c / o) - 1.0
    
    # 2. Add volume conviction to intraday trends
    conviction = CORR(intraday_ret, v, 60)
    raw_mom = (intraday_ret + overnight_ret) * conviction

    # 3. Direct Amihud liquidity impact: captures price impact per ruble volume
    # This is more robust than high-low spread estimators for this universe.
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_factor = 1.0 / (1.0 + RANK(amihud))

    # 4. Composite Alpha with liquidity tilt
    raw_signal = raw_mom * liq_factor
    
    # 5. Long-term smoothing to enforce slow-factor regime
    # span=252 aligns with annual trends and reduces turnover costs significantly.
    smoothed_signal = EMA(raw_signal, span=252)

    # 6. Beta-Neutralization: Remove market beta component to isolate idiosyncratic alpha
    # Harness already enforces neutrality, but this stabilizes the projection.
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 7. Regime-Contingent Volatility Scaling
    # Use sigmoid-like dampening to prevent extreme signals during volatility spikes
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate.clip(0, 5)

    # Final cross-sectional standardization for stable ranking
    return ZSCORE(final_signal)