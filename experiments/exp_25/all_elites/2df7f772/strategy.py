from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    cp = c.shift(1)

    # 1. Microstructure: Overnight gap normalized by Parkinson volatility
    # Captures microstructure inefficiencies during market open
    gap = (o - cp) / (cp + 1e-9)
    log_range = np.log(h / (l + 1e-9))
    parkinson = (log_range ** 2) / (4.0 * np.log(2.0))
    gap_signal = ZSCORE(gap / (EMA(parkinson, 20) + 1e-9))

    # 2. Liquidity: Volume abnormality to filter tradeable signals
    # Identifies abnormal activity as a proxy for regime shift
    adv60 = TS_MEAN(v, 60)
    abn_vol = ZSCORE(v / (adv60 + 1e-9))

    # 3. Trend: Price deviation from recent mean, normalized
    # Captures momentum exhaustion/friction
    price_mean = EMA(c, 20)
    friction = ZSCORE((c - price_mean) / (c + 1e-9))

    # 4. Integrated Signal
    # Interaction: Gap * Liquidity * Friction
    # Cross-sectional logic ensures we rank stocks relative to peers
    raw_alpha = gap_signal * abn_vol * friction

    # 5. Stability: Smoothing with 40-period window to manage turnover
    # Balances responsiveness with objective constraints
    smoothed_alpha = EMA(raw_alpha, 40)

    # 6. Rank for long-only book stability
    return RANK(smoothed_alpha)