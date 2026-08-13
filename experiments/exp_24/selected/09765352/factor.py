from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    # Using adj_close, vwap, volume, and high/low to build signal
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure component: VWAP relative premium
    # Measures if price is trading at a premium/discount to the average pool liquidity
    vwap_divergence = (c / (vw + 1e-9)) - 1

    # 2. Volatility normalization: Parkinson range to focus on meaningful price movement
    # Ln(H/L)^2 captures volatility without over-reacting to temporary noise
    range_vol = (h / l).rolling(5).mean()
    vol_adj = 1.0 / (range_vol + 1e-9)

    # 3. Liquidity component: Volume turnover
    # Abnormal volume provides confirmation of the trend strength
    vol_norm = v / v.rolling(20).mean()

    # Combine signals: VWAP-drift * Volatility-weight * Liquidity-Confirmation
    raw_signal = vwap_divergence * vol_adj * vol_norm

    # 4. Decay and smoothing: EMA for better information persistence
    # Half-life of 20 days strikes a balance between churn and responsiveness
    smoothed_signal = EMA(raw_signal, 20)

    # 5. Market-neutralization: Cross-sectional ZSCORE to remove market-wide beta effect
    # Ensures the signal focuses on idiosyncratic alpha components
    neutral_signal = ZSCORE(smoothed_signal)

    # Return cross-sectional ranking for long-only book stability
    return RANK(neutral_signal)