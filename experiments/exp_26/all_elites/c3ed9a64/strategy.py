from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: Calculate 60-day USDRUB trend
    # Avoids trading during high-FX-volatility noise regimes
    macro_trend = usdrub.rolling(60).mean() / usdrub.shift(60) - 1
    regime_mask = (macro_trend.abs() < 0.05).astype(float) # Deactivate if FX volatility exceeds threshold

    # 2. Overnight Gap with Volume-Conviction
    # Weigh gap importance by relative volume to capture institutional flow
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (volume / (vol_mean + 1e-6))
    
    # Increased EMA window to 120 to reduce rank churn and turnover costs
    gap_signal = EMA(gap_conviction, 120)
    
    # 3. Intraday Price Pressure (Mean Reversion Component)
    # Captures intraday overextension relative to VWAP
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Microstructure friction estimator (Corwin-Schultz)
    # Capture spread as liquidity proxy, stabilized with longer EMA
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, 1.0), 252)
    
    # 5. Composite Alpha with Volatility Scaling
    # Scale by 60-day volatility to prioritize lower-risk alpha
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = ((0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling) * regime_mask
    
    # Final cross-sectional ranking to standardize alpha
    return ZSCORE(raw_signal)