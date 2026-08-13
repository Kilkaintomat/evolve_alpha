from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap with Log Volume-Conviction
    # Reduced sensitivity to volume outliers using log-scaling to improve signal stability
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * np.log1p(volume / (vol_mean + 1e-6))
    
    # Increased EMA span to 90 to significantly lower turnover (churn reduction)
    gap_signal = EMA(gap_conviction, 90)
    
    # 2. Intraday Price Pressure (Mean Reversion Component)
    # Normalizing relative to VWAP to capture execution-driven price deviations
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator (Corwin-Schultz)
    # Using a 252-day EMA for smoother estimation of spread to reduce noisy signal flipping
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, 1.0), 252)
    
    # 4. Macro Regime Gating
    # Modulation by 60-day USDRUB trend to deactivate signal during FX-volatility spikes
    fx_trend = (usdrub / usdrub.shift(60) - 1.0)
    regime_mod = 1.0 / (1.0 + 10.0 * fx_trend.abs())
    
    # 5. Composite Alpha with Long-Term Volatility Scaling
    # Increased volatility window to 60 days to capture more persistent risk regimes
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling * regime_mod
    
    # 6. Final normalization for cross-sectional ranking
    # ZSCORE ensures the factor is stable across different market environments
    return ZSCORE(raw_signal)