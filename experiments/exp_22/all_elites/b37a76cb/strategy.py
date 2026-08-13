from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    
    # 1. Overnight Gap: Sentiment signal for idiosyncratic overnight moves
    gap = (o / SHIFT(c, 1)) - 1.0
    # Gap persistence metric: condition the gap signal on market regime
    gap_regime = TS_CORR(gap, mkt_ret, 20)
    gap_signal = gap * gap_regime
    
    # 2. Structural Trend Strength Filter: identify periods of price discovery
    trend_strength = RSQUARE_T(adj_c, 22)
    
    # 3. Microstructure: Amihud-lite liquidity proxy to differentiate from pure momentum
    # capture the turnover per unit return as a measure of friction
    amihud = val / (ret.abs() + 1e-4)
    
    # 4. Momentum Component: 60-day price change
    mom = (adj_c - SHIFT(adj_c, 60)) / SHIFT(adj_c, 60)
    
    # 5. Composite signal generation
    # Boost the conditional gap signal (policy_bias) and normalize via RANK
    raw_signal = (2.0 * RANK(gap_signal)) + RANK(mom) + RANK(trend_strength) - (0.5 * RANK(amihud))
    
    # 6. Smoothing with 10-bar EMA to reduce turnover costs (turnover_optimization)
    smoothed_signal = EMA(raw_signal, 10)
    
    # Final normalization to output a continuous cross-sectional factor
    return ZSCORE(smoothed_signal)