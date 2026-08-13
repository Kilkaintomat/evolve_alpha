from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates a microstructure-based alpha factor with improved stability.
    - Extracts pricing/volume via unstacking.
    - Uses 252-day decay for long-term trend persistence.
    - Beta-neutralizes using 60-day window for adaptive risk management.
    - Normalizes via RANK to keep cross-sectional distribution uniform.
    """
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure friction: Price-VWAP divergence
    # Numerical stability via small epsilon
    vwap_pressure = (close - vwap) / (vwap + 1e-12)

    # 2. Smooth signal over 252 days to trade lower turnover
    # Longer memory increases rank autocorrelation and reduces churn
    smoothed_signal = DECAYLINEAR(vwap_pressure, 252)

    # 3. Residualize against market using 60-day adaptive beta
    # Short window allows the factor to adjust to changing market regimes
    beta = REGBETA(ret, mkt_ret, 60)
    neutralized = smoothed_signal - (beta * mkt_ret.shift(1))

    # 4. Liquidity dampener using turnover
    # Rank the turnover to avoid extreme weightings
    liquid_weight = RANK(turnover.rolling(20).mean())
    
    # 5. Final cross-sectional ranking
    # Normalize result to ensure consistent selection in the long-only book
    final_factor = RANK(neutralized * liquid_weight)

    return final_factor