from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data fields to wide format
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price-Volume Correlation: microstructure conviction proxy (60d)
    # Helps differentiate sustainable trend from speculative spikes.
    ret = (adj_close / adj_close.shift(1)) - 1.0
    pv_conviction = TS_CORR(ret, volume, 60)
    
    # 2. Liquidity-adjusted Momentum: turnover-normalized returns
    # Median filter over 60 days ensures liquidity stability.
    liquidity_filter = turnover.rolling(60).median()
    raw_mom = ret / (liquidity_filter + 1e-9)
    
    # Volatility normalization stabilizes the impact of high-volatility regimes.
    vol_adj_mom = raw_mom / (TS_STD(raw_mom, 60) + 1e-9)
    
    # 3. Macro-Regime Alignment: Currency trend gate (5-day)
    # Captures regime-specific alpha, though smoothed by 10-day EMA to reduce churn.
    macro_gate = EMA(usdrub.pct_change(1).rolling(5).mean(), 10)
    
    # 4. Composite signal with structural smoothing
    # EMA span 60 forces persistence, addressing high turnover penalty.
    factor = EMA(vol_adj_mom * macro_gate + pv_conviction, 60)

    # 5. Final Cross-Sectional Ranking
    # ZSCORE/RANK combination bounds the cross-section for cleaner port construction.
    return RANK(ZSCORE(factor))