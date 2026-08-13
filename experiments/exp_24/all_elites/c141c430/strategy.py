from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Beta-neutralized idiosyncratic return (63-day window to capture more recent market sensitivity)
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: VWAP divergence (volume-price interplay)
    # Divergence from VWAP captures execution pressure and potential reversal
    pressure = (c - vwap) / (c + 1e-9)

    # 3. Macro conditioning: USDRUB trend sensitivity
    # Normalize USDRUB trend to differentiate signal from beta-momentum
    usd_trend = (usdrub / EMA(usdrub, 126)) - 1.0

    # 4. Liquidity-adjusted alpha
    # Using turnover ratio instead of ruble value for scale-invariance across caps
    liq_adj = res_ret / (turnover + 1e-6)
    
    # 5. Composite signal generation
    # Combine idiosyncratic alpha, microstructure pressure, and macro conditioning
    raw_signal = (0.5 * liq_adj + 0.3 * pressure + 0.2 * usd_trend)

    # 6. Smoothing: Use 60-day DECAYLINEAR to improve reactivity vs 250-day EMA
    # This balances turnover reduction with signal adaptation to new information
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 7. Final cross-sectional rank for long-only book participation
    return RANK(smoothed)