from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Capture price exhaustion relative to VWAP
    # Divergence from daily average price often signifies liquidity pressure
    vwap_pressure = (close - vwap) / (close + 1e-9)

    # 2. Trend: Using SLOPE_T for a smoother trend measure than raw returns
    # 60-bar lookback matches the target liquidity window for consistency
    trend = SLOPE_T(close, 60)

    # 3. Macro Regime: Normalize by USDRUB trend to account for FX-risk regimes
    # This dampens signals in high-volatility macro environments
    fx_regime = 1.0 / (1.0 + EMA(usdrub.diff().abs(), 60))

    # 4. Combine signals: Liquidity-pressure + Trend interact via regime-conditioning
    # Using multiplicative interaction to prioritize trend strength when liquidity is stable
    raw_signal = (trend * vwap_pressure) * fx_regime

    # 5. Smoothing and Turnover Control: 
    # Use a 60-bar EMA to align with the target autocorrelation (>0.9)
    # Normalizing by median turnover (EMA 60) to prevent illiquid noise dominance
    turnover_dampener = EMA(turnover, 60)
    smoothed_signal = EMA(raw_signal, 60) / (turnover_dampener + 1e-9)

    # 6. Final Ranking: ZSCORE ensures stable cross-sectional positioning
    # This creates a neutral, robust relative-performance ranking
    return ZSCORE(smoothed_signal)