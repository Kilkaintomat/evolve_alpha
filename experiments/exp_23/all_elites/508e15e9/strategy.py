from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide frames for vectorization
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: Use USDRUB trend to condition the signal sign
    # Captures regime-dependent bias in Russian equities
    usdrub_trend = (usdrub - usdrub.shift(20)) / (usdrub.shift(20) + 1e-12)
    regime_filter = usdrub_trend.clip(-0.1, 0.1)

    # 2. Volatility-adjusted micro-price pressure
    # Parkinson range as a cleaner volatility proxy than daily returns
    range_vol = (high / (low + 1e-12)).pipe(lambda x: x.rolling(20).mean())
    vwap_pressure = (close - vwap) / (vwap + 1e-12)
    
    # Combine into a microstructure signal
    raw_signal = vwap_pressure / (range_vol + 1e-12)
    
    # 3. Residualize against market to ensure pure alpha
    # Subtract beta exposure to improve B2 book performance
    beta = REGBETA(raw_signal, mkt_ret, 252)
    residual_signal = raw_signal - beta.shift(1) * mkt_ret

    # 4. Apply regime filter and persistent smoothing
    # Use DECAYLINEAR(60) to ensure high rank autocorrelation (>0.9)
    alpha = residual_signal * regime_filter
    smoothed_alpha = DECAYLINEAR(alpha, 60)

    # Rank across cross-section for neutral long-only exposure
    return RANK(smoothed_alpha)