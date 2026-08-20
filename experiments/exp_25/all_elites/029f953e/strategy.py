from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Normalized price divergence relative to VWAP
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Parkinson Volatility: Use the high-low range as a proxy for intraday volatility pressure
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
    vol_norm_pressure = price_pressure / (EMA(parkinson_vol, 30) + 1e-9)

    # 3. Overnight Gap component: capture information diffusion pre-market
    gap = (o / (prev_c + 1e-9)) - 1.0

    # 4. Signed Liquidity Conviction: return/volume correlation
    ret = (c / (prev_c + 1e-9)) - 1.0
    vol_conviction = TS_CORR(ret, v, 20)

    # 5. Abnormal Volume for Liquidity Conditioning
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)

    # 6. Integrated Signal Construction
    # Combining price-pressure, overnight information, and signed liquidity dynamics
    raw_signal = (vol_norm_pressure + gap) * abn_vol * vol_conviction

    # 7. Persistence Enforcement: 30-day EMA to balance responsiveness with turnover
    # Shorter window reduces lag compared to the previous 60-day EMA
    smoothed_alpha = EMA(raw_signal, 30)

    # 8. Final cross-sectional ranking
    return RANK(smoothed_alpha)