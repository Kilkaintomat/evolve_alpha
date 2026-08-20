from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic return: Beta-neutralized return for market-orthogonality
    # Using 126-day window to stabilize beta estimates over the regime
    beta = REGBETA(ret, mkt, 126)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure: VWAP-close divergence as a reversal/mean-reversion pressure
    # ZSCORE ensures cross-sectional comparability
    v_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 3. Lead-Lag mechanism: sensitivity of stock returns to previous market regime
    # Still using 20-day window for sensitivity to maintain fast-alpha component
    market_sensitivity = REGBETA(ret, mkt, 20)
    lead_lag = market_sensitivity * mkt.shift(1)

    # 4. Signal Synthesis: Blend slow idiosyncratic trend with fast microstructure
    # Shifted trend signal to 126-day EMA to reduce turnover and churn
    trend_signal = EMA(resid_ret, 126)
    
    # Weighted combination: focus on the persistent trend (0.6) vs noise (0.2, 0.2)
    combined_alpha = (0.6 * trend_signal) + (0.2 * v_pressure) + (0.2 * ZSCORE(lead_lag))

    # 5. Final RANK: Normalizing output for the long-only book
    # Rank ensures robustness to outliers in a cross-sectional framework
    return RANK(combined_alpha)