from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Abnormal turnover proxy (liquidity weight)
    # Normalizing turnover helps identify stocks with outsized interest
    adv60 = TS_MEAN(val, 60)
    abnormal_turnover = val / (adv60 + 1e-9)

    # 2. Price-VWAP divergence (mean-reversion anomaly)
    # Divergence from VWAP captures intraday price pressure
    divergence = (c - vwap) / (c + 1e-9)

    # 3. Parkinson volatility proxy
    # High intraday range can signify excess noise or risk; penalized below
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2))
    
    # 4. Integrate signal: Liquidity-weighted divergence normalized by vol penalty
    # Penalize high Parkinson range to focus on structurally stable trends
    raw_signal = (divergence * abnormal_turnover) / (1.0 + ZSCORE(parkinson))

    # 5. Smoothing and Ranking
    # Use DECAYLINEAR to enforce persistence and reduce daily churn
    # 20-bar window balances responsiveness with turnover cost
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 6. Final cross-sectional rank for long-only book
    return RANK(smoothed)