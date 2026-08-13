from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for per-security operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_lag = SHIFT(c, 1)
    
    # 1. Decompose returns into overnight and intraday components
    # Overnight gap captures reaction to news; intraday captures drift
    overnight_ret = (o / c_lag.replace(0, np.nan)) - 1.0
    intraday_ret = (c / o) - 1.0
    
    # 2. Volume-weighted trend conviction
    # Captures flow persistence more reliably than simple correlation
    conviction = EMA(ret * v, 30) / (EMA(v, 30) + 1e-9)
    
    # 3. Combine components with weightings reflecting information horizon
    # Emphasize intraday drift and overnight gaps differently
    raw_signal = (intraday_ret * 0.7 + overnight_ret * 0.3) * conviction
    
    # 4. Liquidity-scaling to focus on high-capacity names
    # Inverse turnover ranking helps filter out noisy, low-liquidity assets
    turnover = panel['turnover'].unstack('secid')
    liq_factor = 1.0 / (1.0 + RANK(turnover.rolling(20).median()))
    
    # 5. Beta-Neutralization to isolate idiosyncratic alpha
    # Ensures the signal is not just a proxy for broad market movement
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = (raw_signal * liq_factor) - (beta_val.shift(1) * mkt)
    
    # 6. Regime-Contingent Volatility Scaling
    # Dampens signal intensity during high market volatility to prevent churn
    vol_gate = 1.0 / (TS_STD(mkt, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate.clip(0.5, 2.0)

    # Final cross-sectional standardization ensures stable, ranking-based portfolio construction
    return ZSCORE(final_signal)