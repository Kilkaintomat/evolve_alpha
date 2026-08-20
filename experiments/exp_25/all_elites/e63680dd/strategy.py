from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    # ZSCORE ensures the signal is centered and scaled across the cross-section
    price_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap: Capture information diffusion from overnight sessions
    # This signal is orthogonal to the intraday VWAP mean-reversion
    gap = ZSCORE(o / (SHIFT(c, 1) + 1e-9) - 1.0)

    # 3. Parkinson Volatility: Filter out high-volatility noise
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
    vol_norm = 1.0 / (EMA(parkinson_vol, 40) + 1e-9)

    # 4. Abnormal Volume for Liquidity Conditioning
    # Signals are weighted by volume conviction relative to 60-day mean
    adv60 = TS_MEAN(v, 60)
    abn_vol = ZSCORE(v / (adv60 + 1e-9))

    # 5. Integrated Signal Construction
    # Combine volatility-normalized pressure with gap and abnormal volume interaction
    # The multiplication acts as a conditional gate for liquid, high-conviction periods
    raw_signal = (price_pressure + gap) * abn_vol * vol_norm

    # 6. Persistence Enforcement: 40-day EMA to balance responsiveness with turnover
    # Reduced window from 60 to 40 to better match current microstructure dynamics
    smoothed_alpha = EMA(raw_signal, 40)

    # 7. Final cross-sectional ranking
    # RANK ensures ordinal stability required for the long-only selection book
    return RANK(smoothed_alpha)