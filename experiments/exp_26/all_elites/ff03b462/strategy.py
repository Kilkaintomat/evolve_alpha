from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, SHIFT, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using adjusted prices
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    close_lag = SHIFT(close, 1)

    # 1. Microstructure: Volume-weighted relative return to capture liquidity-price drift
    # Divergence from daily VWAP proxy (value/volume) captures intraday pressure
    vwap_proxy = value / (vol + 1e-9)
    price_drift = (close / vwap_proxy) - 1
    
    # 2. Overnight Gap: Sentiment reversal indicator; negative impact on momentum
    # Using ZSCORE to normalize the gap before incorporation into the composite
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    norm_gap = ZSCORE(gap)

    # 3. Abnormal Volume: Intensity of trading relative to 60-day trend
    # Captures institutional flow conviction; normalized to prevent extreme outliers
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # 4. Momentum: 60-day trend measure; normalized to align with other components
    momentum = ZSCORE((close / SHIFT(close, 60)) - 1)

    # Composite signal: Additive combination to prevent single-factor dominance
    # We subtract the gap to capture overnight mean-reversion, add momentum and vol-conviction
    # The microstructure drift adds an independent, lower-correlation alpha signal
    raw_signal = abnormal_vol + momentum - norm_gap + ZSCORE(price_drift)

    # 5. Smoothing: Use a 30-day span to balance sensitivity and turnover costs
    # Reduction from 40 to 30 to increase signal responsiveness to recent regimes
    smoothed = EMA(raw_signal, span=30)
    
    # 6. Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed)