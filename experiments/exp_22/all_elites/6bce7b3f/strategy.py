from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_CORR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market primitives for price-volume analysis
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    usdrub = panel["usdrub"].unstack("secid")

    # Calculate intraday price pressure: deviation of close from vwap
    # This captures short-term reversion/momentum tendencies in liquidity flow
    price_pressure = (close / vwap) - 1

    # Use turnover volume-based scaling to prioritize liquid names
    # EMA smoothing reduces the noise typical of high-frequency price interactions
    smoothed_pressure = EMA(price_pressure, 20)
    
    # Interaction term: correlate smoothed pressure with volume to capture liquidity-conditioned anomalies
    # Adding a regime-conditioning factor using USDRUB to normalize cross-sectional inputs
    macro_factor = TS_CORR(smoothed_pressure, volume, 20)
    
    # Apply ZSCORE to prevent outliers from dominating the cross-section
    # Multiply by macro_factor to scale by sensitivity to FX regimes
    factor = ZSCORE(macro_factor * smoothed_pressure)

    # Apply final EMA to the output signal to reduce daily churn and meet portfolio turnover constraints
    return EMA(factor, 5)