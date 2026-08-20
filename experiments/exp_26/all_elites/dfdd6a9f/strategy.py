from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Raw pricing data extraction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Overnight vs Intraday Decomposition
    # Overnight gap captures reaction to news; intraday drift captures momentum
    overnight_gap = (open_p / SHIFT(close, 1)) - 1
    intraday_drift = (close / open_p) - 1
    
    # 2. Volatility Regime Filter
    # Parkinson volatility provides a more robust intraday noise proxy than std
    parkinson = ((high / (low + 1e-9)).apply(lambda x: x**2 / 4 / 0.693))
    # Smooth volatility to identify local regime shifts
    vol_regime = parkinson.rolling(20).mean()
    
    # 3. Abnormal Liquidity Flow
    # Institutional flow filter based on volume relative to 252-day trend
    avg_vol = volume.rolling(252).mean()
    abnormal_vol = volume / (avg_vol + 1e-9)
    
    # 4. Mechanism Interaction
    # We extract alpha from the cross-section of drift, conditioned by liquidity
    # Inverse volatility scaling prevents crowding into high-noise names
    signal = (intraday_drift - overnight_gap) * abnormal_vol / (vol_regime + 0.1)
    
    # 5. Stability and Normalization
    # EMA smoothing reduces churn; ZSCORE ensures beta-neutrality alignment
    smoothed_signal = EMA(signal, span=10)
    return ZSCORE(smoothed_signal)