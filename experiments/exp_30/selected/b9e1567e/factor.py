from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Beta-residual returns for idiosyncratic momentum
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Overnight gap signal: captures institutional rebalancing/news at market open
    overnight_gap = (o / SHIFT(c, 1)) - 1
    
    # Liquidity scaler: Amihud measure to penalize illiquid and noisy price action
    # Using a 60-bar median to align with liquidity filtering constraints
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)
    
    # Combined signal: Idiosyncratic momentum - gap reversal
    # The reversal component helps mitigate mean-reversion risk at the hourly level
    raw_signal = (EMA(res_ret, 20) - overnight_gap) * liquidity_scaler
    
    # Smoothing: 20-bar decaylinear to balance information persistence and execution turnover
    # Faster decay helps capture alpha decay horizon (2-5 bars)
    smoothed_alpha = DECAYLINEAR(raw_signal, 20)
    
    # Return ZSCORE to ensure robust cross-sectional ordering
    return ZSCORE(smoothed_alpha)