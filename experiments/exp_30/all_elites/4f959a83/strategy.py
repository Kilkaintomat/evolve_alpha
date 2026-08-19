from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_c = SHIFT(adj_c, 1)
    
    # 1. Beta-Residualization: Estimate beta on 250-bar window and remove market component
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
    
    # 2. Overnight Gap Signal: Captures gap-fill dynamics often mispriced at open
    gap = (open_p - prev_c) / prev_c
    
    # 3. Combine idiosyncratic return with overnight gap
    # We combine these as they represent different sources of alpha
    raw_signal = 0.6 * res_ret + 0.4 * gap
    
    # 4. Smoothing: Apply DECAYLINEAR(60) to stabilize the ranking and reduce turnover costs
    # This addresses the high turnover penalty observed in parent programs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 5. Cross-sectional ZSCORE to ensure proper ranking for long-only book
    return ZSCORE(smoothed_signal)