from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: Normalized Amihud illiquidity (rank-based to avoid magnitude bias)
    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
    micro_signal = -RANK(illiquidity)

    # 2. Sentiment: Z-scored overnight gap, smoothed to reduce noise
    sentiment = ZSCORE(EMA((o / c.shift(1)) - 1.0, 5))

    # 3. Momentum: 20-day trend normalized by Parkinson range volatility
    # Parkinson range provides more robust volatility estimate than standard deviation
    parkinson_vol = (np.log(h / l)**2 / (4 * np.log(2)))
    risk_mom = ZSCORE((adj_c / adj_c.shift(20) - 1.0) / (EMA(parkinson_vol, 20).pow(0.5) + 1e-9))

    # 4. Intraday Range Reversal
    intraday_range = ZSCORE((h - l) / c)

    # 5. Composite signal construction
    # Combining structural components
    raw_signal = micro_signal + sentiment + risk_mom - intraday_range

    # 6. Macro-tilt: Brent trend to adjust signal exposure to market regime
    # Brent movement provides a directional signal for MOEX macro sensitivity
    brent_trend = (brent - brent.shift(60)) / brent.shift(60)
    macro_tilt = np.sign(brent_trend)
    
    # Apply macro tilt and smooth for persistence
    # Window 12 balances responsiveness vs turnover cost
    return DECAYLINEAR(raw_signal * macro_tilt, 12)