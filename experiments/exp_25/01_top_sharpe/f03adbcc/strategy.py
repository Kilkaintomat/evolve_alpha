from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Parkinson Volatility: Use the high-low range as a proxy for intraday volatility pressure
    # Normalizing by volatility filters out noisy, erratic price moves
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
    vol_norm_pressure = price_pressure / (EMA(parkinson_vol, 60) + 1e-9)

    # 3. Abnormal Volume for Liquidity Conditioning
    # Signals are weighted by volume conviction relative to 60-day mean
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)

    # 4. Integrated Signal Construction
    # Combine volatility-normalized pressure with abnormal volume interaction
    # This focuses on persistent mean-reverting pressure in high-conviction liquid periods
    raw_signal = vol_norm_pressure * abn_vol

    # 5. Persistence Enforcement: 60-day EMA to balance responsiveness with turnover control
    # Higher smoothing is critical to reduce the cost of T+1 execution lag
    smoothed_alpha = EMA(raw_signal, 60)

    # 6. Final cross-sectional ranking
    return RANK(smoothed_alpha)