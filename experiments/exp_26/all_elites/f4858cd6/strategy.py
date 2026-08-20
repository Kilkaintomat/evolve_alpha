from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data buffers
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Residual Momentum: Remove market beta to focus on idiosyncratic stock skill
    # Use a 252-day regression window to ensure stability, shifted to avoid look-ahead
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity Adjustment: Normalize momentum by rolling median turnover
    # This prevents illiquid, high-variance names from dominating the cross-section
    liq_norm = turnover.rolling(60).median()
    raw_momentum = residual_ret.rolling(20).mean() / (liq_norm + 1e-9)

    # 3. Macro Regime Alignment: Condition on Brent-beta
    # Identify stocks with recent sensitivity to oil prices as a structural anchor
    regime_beta = REGBETA(ret, brent, 60)
    
    # 4. Synthesize and Smooth: Increase EMA to 60 to reduce churn and transaction costs
    # Targeting rank_autocorr > 0.9 to align with lower turnover fee profile
    combined_signal = raw_momentum * regime_beta
    smoothed_signal = EMA(combined_signal, 60)

    # 5. Final Cross-Sectional Ranking
    # ZSCORE ensures robust ranking across the universe for the portfolio harness
    return ZSCORE(smoothed_signal)