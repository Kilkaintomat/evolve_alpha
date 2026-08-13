from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SIGNEDPOWER, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum (Beta-neutralized)
    # Residualizing against mkt_ret isolates security-specific alpha
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    mom = res_ret.rolling(20).mean()

    # 2. Overnight Information Gap
    # Differentiates overnight microstructure from intraday drift
    gap = (open_p / SHIFT(close, 1)) - 1.0

    # 3. Macro-Conditioned Regime Bias
    # Scale momentum by recent FX trend to provide style independence
    macro_trend = usdrub.pct_change(5).rolling(20).mean()
    
    # 4. Non-Linear Abnormal Turnover
    # Use SIGNEDPOWER to amplify high-conviction liquidity spikes
    avg_turnover = turnover.rolling(120).median()
    abnormal_vol = SIGNEDPOWER(ZSCORE(turnover / (avg_turnover + 1e-9)), 2)

    # 5. Composite Alpha Construction
    # Blend momentum, gap, and liquidity-conditioned macro trend
    raw_signal = (ZSCORE(mom) + ZSCORE(gap)) * abnormal_vol * (1 + macro_trend)

    # 6. Long-horizon smoothing for turnover constraint
    # 120-day EMA reduces high-frequency churn and aligns with execution costs
    smoothed_signal = EMA(raw_signal, 120)

    return ZSCORE(smoothed_signal)