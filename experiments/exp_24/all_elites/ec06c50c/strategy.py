from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].shift(1).unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Execution Pressure: price deviation from VWAP
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Beta-residual construction
    # Use 60-day window for regime-adaptive neutrality
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 3. Momentum in residual space (memory component)
    # Captures short-term persistence of idiosyncratic alpha
    res_momentum = TS_MEAN(res_ret, 5)
    
    # 4. Liquidity-conditioned mechanism
    # Use rank of turnover to isolate stock-specific liquidity shocks
    turnover_ratio = val / (val.rolling(60).median() + 1e-9)
    liq_shock = RANK(turnover_ratio)
    
    # 5. Combine and normalize
    # Summing ZSCORES to maintain consistent signal distribution
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(res_ret) + ZSCORE(res_momentum) - ZSCORE(liq_shock)
    
    # 6. Agility-focused smoothing
    # 15-day decay window balances responsiveness and turnover reduction
    smoothed_signal = DECAYLINEAR(raw_signal, 15)
    
    # Final ranking for eligibility
    return RANK(smoothed_signal)