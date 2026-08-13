from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Microstructure: VWAP deviation signal captures execution pressure
    # Normalized by Parkinson range to account for intraday volatility
    vwap_dev = (c - vwap) / (high - low + 1e-9)
    execution_signal = RANK(vwap_dev)

    # 4. Macro-Conditioning: Continuous scaling based on RUONIA changes
    # Smoother than binary mask to avoid signal discontinuities
    ruonia_change = (ruonia - ruonia.rolling(30).mean()) / (ruonia.rolling(30).std() + 1e-9)
    regime_mask = np.tanh(ruonia_change)

    # 5. Signal Synthesis: Combined components
    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * execution_signal)

    # 6. Recursive Smoothing: Shortened windows for faster adaptation
    # Balances turnover reduction with information decay horizon
    decayed = 0.5 * DECAYLINEAR(raw_signal, 120) + 0.5 * DECAYLINEAR(raw_signal, 252)
    smoothed_signal = EMA(decayed, 60) * regime_mask

    # 7. Final Tail-Risk Management: Volatility normalization using Parkinson range
    # More sensitive to intraday idiosyncratic risk than return standard deviation
    vol_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / vol_adj

    # Cross-sectional rank return for long-only book participation
    return RANK(final_signal)