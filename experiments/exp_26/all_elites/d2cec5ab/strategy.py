from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data from the panel
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Parkinson Volatility: A more robust intraday volatility proxy than standard deviation.
    # Captures price noise without being as sensitive to gaps.
    parkinson = ((high / (low + 1e-9)).apply(lambda x: x.apply(lambda v: (v**2) / 4 / 0.693)))
    vol_smooth = parkinson.rolling(20).mean()
    
    # Abnormal Turnover: Measures deviations from 60-day liquid flow.
    # Useful to identify stocks currently experiencing unusual microstructure pressure.
    avg_turnover = turnover.rolling(60).mean()
    abnormal_vol = turnover / (avg_turnover + 1e-9)
    
    # Mechanism: Rank stocks by high liquidity flow relative to volatility.
    # This targets stocks where price action is supported by volume.
    raw_factor = abnormal_vol / (vol_smooth + 1e-9)
    
    # Smoothing and Z-Scoring provide stability across the cross-section.
    # We use EMA to ensure signal persistence and reduce the turnover regularizer.
    smoothed = EMA(raw_factor, span=20)
    return ZSCORE(smoothed)