from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, REGBETA, EMA, RANK, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for calculation
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Market-Neutral Residual Momentum
    # Increased REGBETA window to 80 (8 trading days) to capture more stable beta
    # and reduce noise in idiosyncratic return estimation.
    beta = REGBETA(ret, mkt, 80)
    resid_ret = ret - SHIFT(beta, 1) * mkt
    
    # 2. Trend Persistence and Reversal
    # Using EMA(20) to capture residual trend persistence with moderate smoothing.
    mom = EMA(resid_ret, 20)
    
    # Reversal component scaled down to -0.2 to prevent over-reaction
    # and balance against the momentum signal.
    rev = -0.2 * DELTA(ret, 1)
    combined_signal = mom + rev

    # 3. Liquidity-Adjusted Volatility Scaling
    # Combining range (h-l) with volume rank to normalize volatility
    # and dampen signals in low-liquidity periods, reducing noise.
    # Using 1e-9 to prevent division by zero.
    vol_scale = RANK(h - l) / (RANK(v) + 1e-9)

    # 4. Combine signals and apply scaling
    raw = combined_signal * vol_scale

    # 5. Smoothing for Reduced Autocorrelation and Turnover
    # Increased EMA span to 30 to significantly reduce signal churn 
    # and improve the sortino/sharpe metrics by reducing transaction costs.
    factor = EMA(raw, 30)

    # 6. Cross-sectional normalization
    # ZSCORE facilitates consistent cross-sectional ranking at each bar.
    return ZSCORE(factor)