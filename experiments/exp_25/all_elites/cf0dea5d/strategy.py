from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Log-transformed to reduce sensitivity to extreme outliers in price pressure
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Liquidity weighting: Use log-normalized volume to stabilize the liquidity adjustment
    # This prevents noisy volume spikes from dominating the ranking
    log_v = np.log(v + 1)
    turnover_ma = log_v.rolling(60).mean()
    vol_adj = log_v / (turnover_ma + 1e-9)
    liquidity_adjusted_pressure = price_pressure * vol_adj

    # 3. Macro-conditioning: Interaction with USDRUB trend to capture currency-sensitive volatility
    # Using a 20-day trend captures structural changes in ruble-denominated asset risk
    usd_trend = usdrub - SHIFT(usdrub, 20)
    macro_interaction = liquidity_adjusted_pressure * usd_trend

    # 4. Stability-focused EMA/DECAYLINEAR interaction
    # Increased smoothing significantly (20-day EMA) to drive autocorrelation > 0.9
    # DECAYLINEAR (120-day) captures the persistent trend component to reduce turnover
    alpha_signal = EMA(macro_interaction, 20)
    trend_signal = DECAYLINEAR(macro_interaction, 120)
    combined_signal = alpha_signal * 0.3 + trend_signal * 0.7

    # 5. Final cross-sectional ranking
    # RANK ensures a robust, distribution-agnostic signal for the long-only book
    return RANK(combined_signal)