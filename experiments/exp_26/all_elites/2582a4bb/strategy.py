from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD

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

    # 1. Overnight Gap with Log-Volume Conviction
    # Using LOG scale reduces impact of extreme volume outliers on signal stability
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * np.log(1 + volume / (vol_mean + 1e-6))
    
    # Increased smoothing to 90 to reduce rank churn and turnover costs
    gap_signal = EMA(gap_conviction, 90)
    
    # 2. Intraday Price Pressure (Mean Reversion Component)
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator (Corwin-Schultz)
    # Robust smoothed spread calculation using 252-day EMA for long-term consistency
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, 0.1), 252)
    
    # 4. Macro Regime Gating
    # Use USDRUB trend to modulate signal intensity based on macro-regime risk
    fx_trend = (usdrub / usdrub.shift(60) - 1.0)
    regime_mod = np.tanh(10.0 * fx_trend)
    
    # 5. Composite Alpha with Long-term Volatility Scaling
    # Scaling by 60-day volatility prevents alpha dominance by transient spikes
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling * regime_mod
    
    # 6. Final normalization for cross-sectional ranking
    # ZSCORE maintains stable factor distribution for the beta-neutral book
    return ZSCORE(raw_signal)