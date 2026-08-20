from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    # Normalized by price to keep the scale consistent across the cross-section
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Liquidity weighting (Amihud-style)
    # Use relative turnover to identify volume-backed price pressure
    turnover_ma = v.rolling(60).mean()
    vol_adj = v / (turnover_ma + 1e-9)
    liquidity_adjusted_pressure = price_pressure * vol_adj

    # 3. Lead-lag interaction with market returns
    # Interaction with 3-day lagged market return helps capture beta-residual predictive power
    lagged_mkt = mkt_ret.shift(3).rolling(5).mean()
    pressure_interaction = liquidity_adjusted_pressure * lagged_mkt

    # 4. Dual-decay mechanism to balance responsiveness and stability
    # Fast 5-day EMA for immediate signal, slow 120-day DECAYLINEAR for trend persistence
    alpha_signal = EMA(pressure_interaction, 5)
    trend_signal = DECAYLINEAR(pressure_interaction, 120)
    combined_signal = alpha_signal * 0.4 + trend_signal * 0.6

    # 5. Final cross-sectional ranking
    # RANK ensures a robust, distribution-agnostic signal for the long-only book
    return RANK(combined_signal)