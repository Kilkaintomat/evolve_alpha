from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Buying vs Selling Pressure Imbalance
    # Contrast upper shadow (selling pressure) with lower shadow (buying pressure)
    daily_range = (h - l).replace(0, 1e-12)
    buy_pressure = (np.minimum(o, c) - l) / daily_range
    sell_pressure = (h - np.maximum(o, c)) / daily_range
    pressure_imbalance = buy_pressure - sell_pressure

    # 2. Abnormal Volume as Liquidity Scaler
    # Isolate institutional flow intensity relative to historical median
    vol_med = vol.rolling(60).median()
    abnormal_vol = vol / (vol_med + 1e-9)

    # 3. Multi-scale Signal Construction
    # Combine imbalance with institutional activity
    raw_signal = pressure_imbalance * abnormal_vol

    # 4. Multi-scale Decay Mechanism
    # Blend short and medium duration signals to capture diverse alpha horizons
    fast_decay = EMA(raw_signal, 5)
    slow_decay = EMA(raw_signal, 60)
    smoothed = (fast_decay + slow_decay) * 0.5

    # 5. Final cross-sectional ranking for beta-neutral robustness
    # Standard RANK ensures stationarity for the beta-neutral projection
    return RANK(smoothed)