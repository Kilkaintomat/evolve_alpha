from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap with range vol suppression
    # Range-vol normalized gap reduces exposure to high-volatility noise
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_signal = gap / (range_vol + 1e-9)

    # 2. Lagged Market Sensitivity: Capture structural lead-lag to IMOEX
    # Uses lagged return-to-market correlation to detect structural alpha
    lagged_mkt_beta = CORR(ret.shift(1), mkt.shift(1), 60)

    # 3. Stabilized Liquidity Filter: Log-transform the volume ratio
    # Log transform prevents single-day volume spikes from dominating the ranking
    adv60 = TS_MEAN(volume, 60)
    liq_filter = np.log1p(volume / (adv60 + 1e-9))

    # 4. Combined alpha
    # Multiplicative interaction between microstructure signal and structural macro-beta
    raw_alpha = (ZSCORE(gap_signal) + ZSCORE(lagged_mkt_beta)) * liq_filter

    # 5. Extended smoothing (120 bars) for target turnover (<10x)
    # Aligns with low-churn requirement to improve selection series Martin ratio
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)

    # 6. Final cross-sectional ranking
    return RANK(smoothed_alpha)