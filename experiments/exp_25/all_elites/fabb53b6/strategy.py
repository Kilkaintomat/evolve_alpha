from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and reversal analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Volatility-adjusted intraday surprise
    # Use log-range (Parkinson) to scale gaps without return-noise distortions
    volatility = np.log((high / (low + 1e-9)) + 1e-9) / (4 * np.log(2))
    gap = (open_p / close.shift(1)) - 1.0
    # Normalize by volatility for stable signal magnitude
    gap_signal = RANK(gap / (volatility + 1e-4))
    
    # 2. Abnormal volume for liquidity conditioning
    # Identify potential exhaustion in regimes of extreme volume
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)
    
    # 3. Execution pressure: VWAP-close divergence
    # Standard friction metric to identify institutional entry/exit pressure
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Decoupled decay scales for balanced persistence (Adaptive Decay)
    # Fast EMA (20d) for overnight signals, slower EMA (60d) for friction to reduce churn
    gap_trend = EMA(CORR(gap_signal, RANK(abn_vol), 20), 20)
    pressure_trend = EMA(vwap_pressure, 60)
    
    # 5. Integrate components for reversal logic
    # Reversal signals derived from gap exhaustion and liquidity pressure
    raw_factor = gap_trend - pressure_trend
    
    # 6. Cross-sectional rank for stable long-only book construction
    # RANK ensures robustness to outliers and keeps the turnover within the 10x-annual budget
    return RANK(raw_factor)