from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Macro-Trend Signal: Capture regime-dependent alpha via USDRUB 120-day trend
    # Sign of trend acts as a regime filter to stabilize performance
    macro_trend = np.sign((usdrub / usdrub.shift(120)) - 1.0)
    
    # 3. Overnight Alpha: Capture gap information
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 4. Liquidity-Risk Filter: Amihud proxy using 60-day median to dampen noise
    # Median is more robust than mean for liquidity filtering in low-churn books
    amihud = (resid_ret.abs() / (value + 1e-10)).rolling(60).median()
    liq_filter = RANK(-amihud)
    
    # 5. Composite signal: Momentum modulated by macro regime and overnight gaps
    # Use 30-day DECAYLINEAR window to improve signal responsiveness
    raw_signal = DECAYLINEAR(resid_ret, 30) * (1.0 + 0.5 * gap) * macro_trend
    
    # 6. Apply liquidity constraint and ZSCORE
    # Liquidity filter reduces signal weight on unstable, high-churn names
    final_signal = raw_signal * liq_filter
    
    return ZSCORE(final_signal)