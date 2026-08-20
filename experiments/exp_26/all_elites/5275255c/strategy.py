from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, ZSCORE, CORR, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for vectorized cross-sectional operations
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Residual return beta-neutralization to ensure market-neutral alpha
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Intraday price pressure as a reversal component
    price_pressure = (close / (vwap + 1e-9)) - 1.0

    # 3. Microstructure conviction using return-volume correlation
    conviction = CORR(residual_ret, volume, 60)

    # 4. Parkinson range-based volatility regime gate
    # Use the high/low range to scale signals during high-volatility regimes
    parkinson_vol = ((np.log(high / (low + 1e-9))) ** 2) / (4 * np.log(2))
    regime_gate = 1.0 / (1.0 + parkinson_vol.rolling(20).mean())

    # 5. Hybrid Alpha Signal
    # Combining reversal, conviction, and regime-gating
    raw_signal = ZSCORE(price_pressure) * conviction * regime_gate

    # 6. Optimized smoothing using DECAYLINEAR to balance persistence and responsiveness
    # 25-day horizon provides a better decay profile for microstructure signals
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # Final cross-sectional rank for stable beta-neutral projection
    return RANK(smoothed_signal)