from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking metrics: adj_close for corporate action safety, vwap for liquidity, and market context.
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta-neutralizing returns: Estimate beta on a 250-bar rolling window to isolate idiosyncratic alpha.
    # Using shift(1) to avoid look-ahead bias.
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Capture intraday pressure: VWAP deviation captures execution friction/liquidity imbalance.
    # We normalize by adj_close to maintain unit consistency.
    vwap_dev = (adj_c - vwap) / (adj_c + 1e-9)
    
    # 3. Capture overnight gap dynamics: Mean reversion of overnight returns.
    prev_c = SHIFT(adj_c, 1)
    overnight_ret = (open_p - prev_c) / prev_c
    
    # 4. Composite signal: Combine residualized returns and microstructure inefficiencies.
    # Alpha is defined by betting against excessive VWAP deviations and overnight gaps.
    raw_alpha = -(vwap_dev + overnight_ret) + resid_ret
    
    # 5. Smoothing for turnover control: 60 bars of decay to ensure persistence and curb churn.
    # This reduces signal turnover to manageable levels for the book simulator.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 6. Final cross-sectional normalization: Ensuring consistent ranking across the 50-name liquid universe.
    return ZSCORE(smoothed_alpha)