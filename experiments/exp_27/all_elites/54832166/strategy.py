from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Microstructure: VWAP pressure (Intraday liquidity imbalance)
    vwap_pressure = (close / vwap) - 1
    
    # 2. Overnight information risk: Gap signal (Sentiment divergence)
    gap = (open_p / SHIFT(close, 1)) - 1
    
    # 3. Volatility Normalization: Parkinson Range Volatility (More robust than close-based vol)
    # Normalizes across high/low volatility regimes to focus on anomalous liquidity shocks
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
    
    # 4. Multi-factor Alpha construction: Non-linear Interaction Kernel
    # Interaction of Z-scored components captures tail-regime behavior better than additive linear sum
    # Conditioned by volume activity to focus on high-conviction institutional flow
    vol_conviction = RANK(volume / TS_MEAN(volume, 60))
    signal_base = ZSCORE(RANK(vwap_pressure)) * ZSCORE(RANK(gap))
    raw_signal = signal_base * vol_conviction / vol_adj

    # 5. Temporal smoothing (126-bar DECAYLINEAR)
    # Extends horizon to half-year cycle to reduce high-churn, lowering turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 126)

    # 6. Final cross-sectional normalization for Beta-Neutral book stability
    return ZSCORE(RANK(smoothed_signal))