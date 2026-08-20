from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Beta calculation for neutralization
    # Use 252-day window to capture long-term beta stability
    beta = REGBETA(ret, mkt, 252)
    # Residual return removes market-correlated noise as requested by B2 performance analysis
    resid_ret = ret - (beta * mkt)

    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight Gap: Captures liquidity shifts from close to open
    gap = (o / (c_prev + 1e-9)) - 1.0

    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
    # Replace binary sign with continuous ZSCORE to improve RankIC stability
    ret_vol_corr = TS_CORR(resid_ret, v, 20)
    corr_zscore = (ret_vol_corr - ret_vol_corr.rolling(60).mean()) / (ret_vol_corr.rolling(60).std() + 1e-9)

    # 4. Integrated Signal Construction
    # Combine intraday pressure and gaps, weighted by the continuous correlation zscore
    raw_signal = (intraday_pressure + gap) * corr_zscore

    # 5. Persistence Enforcement: Increase EMA to 60 days to reduce churn and turnover costs
    # This aligns the factor closer to the 0.9 rank autocorrelation preference
    smoothed_alpha = EMA(raw_signal, 60)

    # 6. Final cross-sectional ranking
    # RANK ensures ordinal stability and robustness to scale
    return RANK(smoothed_alpha)