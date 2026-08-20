from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component with extended decay to lower churn
    # Extended lookback (500) to prioritize structural persistence over noise
    beta = REGBETA(ret, mkt, 120)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 500)

    # 2. Lead-Lag Effect: Interacting lagged market response with individual stock beta
    # Captures slow information diffusion by observing how beta-sensitive stocks respond to yesterday's mkt move
    mkt_lags = mkt.shift(1)
    lead_lag = beta * mkt_lags

    # 3. Microstructure: VWAP divergence to capture institutional price pressure
    # Volume-weighted pressure; rank val to avoid scaling issues
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 4. Volatility Scaling: Rank-based scaling instead of range-based to improve stability
    # This replaces the brittle Parkinson range to improve Martin_recency
    vol_proxy = RANK(ret.rolling(60).std())
    
    # 5. Composite Alpha Construction
    # Combine momentum, lead-lag interaction, and microstructure
    raw_signal = (0.5 * momentum + 0.4 * RANK(lead_lag) - 0.1 * vwap_divergence)
    
    # 6. Normalize signal by rank-volatility and filter by liquid participation
    # Tanh-based participation avoids hard thresholds that cause signal turnover
    norm_signal = raw_signal / (vol_proxy + 0.1)
    liq_rank = RANK(turnover.rolling(60).median())
    final_signal = norm_signal * (0.5 * (1.0 + np.tanh(10 * (liq_rank - 0.1))))

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)