from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Residual Return Extraction: Capture idiosyncratic skill
    # Use 63-day REGBETA to be more responsive to shifts than 252-day
    beta = REGBETA(ret, mkt, 63)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Liquidity Adjustment: Amihud-variant using value turnover
    # Standardizing residuals by value minimizes impact of transient volume spikes
    # Adding 1e-9 avoids division errors in thin trading
    amihud_adj = res_ret / (val + 1e-9)

    # 3. Macro Regime Tilt: Incorporate USDRUB/BRENT trends
    # Use 20-day returns of macro factors to capture regime momentum
    macro_tilt = (usdrub.pct_change(20) + brent.pct_change(20))
    
    # 4. Multi-Component Signal Assembly
    # Combine neutralized residual returns with macro correlation shifts
    raw_signal = amihud_adj * (1.0 + macro_tilt)

    # 5. Temporal Smoothing: Apply DECAYLINEAR to prioritize recent information
    # 60 bars captures a moderate trend while reducing noise-driven churn
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Output cross-sectional ranking for long-only book construction
    return RANK(smoothed)