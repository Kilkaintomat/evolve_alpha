from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = SHIFT(close, 1)

    # 1. Abnormal Volume: Intensity of trading relative to 60-day trend
    # Indicates institutional flow and liquidity conviction.
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 2. Overnight Gap: Measuring overnight news/liquidity effects
    gap = (open_p - close_lag) / (close_lag + 1e-9)

    # 3. Momentum: 60-day trend measure to capture persistent price diffusion
    momentum = (close / SHIFT(close, 60)) - 1

    # 4. Volatility Scaling: Parkinson range to penalize lottery-ticket stocks (high-volatility/low-conviction)
    # Using high/low ratio as a proxy for range; inversed to filter high-vol junk.
    parkinson = (high / (low + 1e-9)).rolling(20).mean()
    vol_scaler = 1.0 / (parkinson + 0.1)

    # Combine into a composite signal: Volume shock * Gap * Trend * Vol-filter
    # The interaction captures high-conviction events rather than simple price levels.
    raw_signal = abnormal_vol * gap * momentum * vol_scaler

    # 5. Smoothing: Use a larger span (40) to dampen signal churn and lower turnover costs.
    smoothed = EMA(raw_signal, span=40)
    
    # 6. Normalize cross-sectionally to ensure beta-neutral robustness.
    return ZSCORE(smoothed)