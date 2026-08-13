from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations.
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP-relative price pressure.
    # Divergence from VWAP captures mean-reversion or momentum pressure.
    vwap_divergence = (c / (vwap + 1e-9)) - 1.0
    
    # 2. Path Quality: Parkinson Range Volatility.
    # Captures intraday dispersion; more robust to noise than return standard deviation.
    parkinson = (np.log(np.maximum(h / (l + 1e-9), 1.0001))**2).rolling(20).mean()
    
    # 3. Liquidity weighting to filter noise and maintain stable signal quality.
    # Turnover is used as a denominator to scale signal by trade intensity.
    turnover = panel['turnover'].unstack('secid')
    liq_adj = 1.0 / (TS_MEAN(turnover, 20) + 1e-9)
    
    # 4. Multi-scale smoothing: Combine fast and slow signals to diversify capture.
    # DECAYLINEAR balances responsiveness with the turnover regularizer constraint.
    raw_signal = vwap_divergence / (parkinson + 1e-9) * liq_adj
    fast_comp = DECAYLINEAR(raw_signal, 15)
    slow_comp = DECAYLINEAR(raw_signal, 60)
    combined = 0.4 * fast_comp + 0.6 * slow_comp
    
    # 5. Final Z-score normalization for consistent ranking across the cross-section.
    return ZSCORE(combined)