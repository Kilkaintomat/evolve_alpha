from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate intraday gap: (Close - Open) / Open relative to (Open - PrevClose) / PrevClose
    # This captures the intraday drift vs overnight reversal anomaly
    prev_close = close.shift(1)
    overnight = (open_p / prev_close - 1)
    intraday = (close / open_p - 1)
    gap_signal = intraday - overnight
    
    # Parkinson range volatility as a scaling factor for signal conviction
    # Log(H/L)^2 captures intraday volatility without overnight gap noise
    parkinson = (np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    vol_norm = parkinson.rolling(20).mean().pow(0.5)
    
    # Scale signal by volatility and apply EMA to reduce churn
    # The division by vol_norm ensures that signals are weighted by their risk-adjusted conviction
    scaled_signal = gap_signal / (vol_norm + 1e-6)
    
    # Use a faster smoothing window (15-bar) to improve decay horizon
    # Shorter window addresses turnover_optimization by reacting faster to market micro-regimes
    smoothed = EMA(scaled_signal, 15)
    
    # Return cross-sectional RANK to provide a stable, beta-neutral book input
    # RANK is more robust to extreme outliers than ZSCORE, improving style_max_corr metrics
    return RANK(smoothed)