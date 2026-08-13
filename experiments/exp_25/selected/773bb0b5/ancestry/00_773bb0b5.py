from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives; adj_close for momentum, open/close for overnight gaps, vwap for pressure
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    tv = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Corrected Parkinson Range Volatility: (High/Low)^2 in log space
    # Fixed the 'l' definition bug; using 20-day rolling window
    parkinson = (h / (l + 1e-9)).apply(lambda x: x.rolling(20).apply(lambda y: (np.log(y)**2).mean())**0.5)

    # 2. Microstructure Pressure: Divergence from VWAP
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 3. Overnight Gap Signal: Captures information diffusion between close and next open
    gap = (o / c.shift(1)) - 1.0

    # 4. Abnormal Volume Gate: Filter for significant liquidity events
    # Prevents small-cap noise from dominating the ranking
    vol_avg = TS_MEAN(tv, 20)
    abnormal_vol = tv / (vol_avg + 1e-9)
    vol_gate = (abnormal_vol > 1.0).astype(float)

    # 5. Combine signals: pressure + gap, conditioned by volume and volatility
    raw_signal = (vwap_pressure + gap) * vol_gate / (parkinson + 1e-9)

    # 6. Market Trend Conditioning: align signal with broader market regime
    mkt_trend = np.sign(TS_MEAN(mkt_ret, 20))
    conditioned_signal = raw_signal * mkt_trend

    # 7. Temporal Smoothing: Increased to 90 bars to prioritize persistent alpha and lower churn
    # This combats the high signal turnover observed in the parent
    smoothed = DECAYLINEAR(conditioned_signal, 90)

    # 8. Final cross-sectional rank for stable long-only book construction
    return RANK(smoothed)