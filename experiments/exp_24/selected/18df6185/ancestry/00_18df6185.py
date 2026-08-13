from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic return: Beta-neutralized return for market-orthogonality
    beta = REGBETA(ret, mkt, 42)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure: VWAP-close divergence as a reversal/mean-reversion pressure
    # Captured as a fast-decaying signal to correct for temporary liquidity shocks
    v_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 3. Lead-Lag mechanism: sensitivity of stock returns to previous market regime
    # This captures cross-sectional anomalies in response to market volatility/direction
    market_sensitivity = REGBETA(ret, mkt, 20)
    lead_lag = market_sensitivity * mkt.shift(1)

    # 4. Signal Synthesis: Blend slow idiosyncratic trend with fast microstructure
    # Using a 60-day EMA for the trend to keep it responsive (replaces 126-day DECAYLINEAR)
    trend_signal = EMA(resid_ret, 60)
    combined_alpha = (0.5 * trend_signal) + (0.3 * v_pressure) + (0.2 * ZSCORE(lead_lag))

    # 5. Final RANK: Normalizing output for the long-only book
    # Rank ensures robustness to outliers in a cross-sectional framework
    return RANK(combined_alpha)