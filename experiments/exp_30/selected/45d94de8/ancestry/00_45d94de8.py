from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate overnight gap and Parkinson volatility for intraday range context
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()

    # Normalize volume to identify abnormal trading intensity
    # Use non-linear square root scaling to prevent over-dampening high-conviction events
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = (volume / (avg_vol + 1e-9)).clip(0, 5)
    vol_filter = volume_ratio.pow(0.5)
    
    # Mechanism: Reversal of overnight gap conditioned by volume and volatility
    # Dividing by Parkinson vol stabilizes signal in high-noise regimes
    raw_signal = -1.0 * gap / (1.0 + vol_filter * parkinson_vol)

    # Smooth the signal with a longer-horizon DECAYLINEAR to improve persistence
    # 120-bar window balances responsiveness with reduced annual turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Normalize via ZSCORE for robust cross-sectional ranking
    # Prevents extreme outliers from dominating the 50-stock long-only book
    return ZSCORE(smoothed_signal)