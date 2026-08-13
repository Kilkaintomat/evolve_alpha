from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, TS_STD, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data for cross-sectional processing
    # Use adj_close for returns to account for corporate actions
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Volume-Price divergence (VWAP vs Close)
    # Captures price pressure and liquidity-driven momentum drift
    price_pressure = (c / vwap) - 1.0
    conviction = CORR(price_pressure, v, 60)
    raw_signal = price_pressure * conviction
    
    # 2. Non-linear Liquidity Gate: Amihud-based illiquidity penalty
    # Use a longer window to prevent alpha suppression during transient spikes
    amihud = (ret.abs() / (val + 1e-9)).rolling(120).median()
    liq_factor = 1.0 / (1.0 + 5.0 * amihud)
    
    # 3. Alpha Composition: Combine microstructure pressure with liquidity scaling
    conditioned_signal = raw_signal * liq_factor
    
    # 4. Decay-Linear Smoothing: Improve persistence and reduce signal churn
    # Maintain 252-day smoothing to address the turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(conditioned_signal, 252)
    
    # 5. Beta-neutralization: Remove market exposure to isolate idiosyncratic alpha
    # Use 60-day window to remain responsive to regime-shifts in systemic risk
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 6. Final Volatility Normalization: Prevent signal blow-up
    # Use a 60-day rolling STD for more stable scaling than high-frequency range metrics
    vol_gate = 1.0 / (TS_STD(neutral_signal, 60) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Return standardized cross-sectional alpha for optimal B2 projection
    return ZSCORE(final_signal)