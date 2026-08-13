from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data streams
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Trend in FX to modulate signal risk exposure
    # Use 20-day trend to bias signals based on prevailing macro regime
    macro_trend = usdrub.diff(20).rolling(20).mean()
    macro_bias = np.sign(macro_trend)

    # 2. Microstructure: Volatility-adjusted shadow momentum
    # Capture intraday range expansion vs contraction
    range_ = (high - low + 1e-9)
    shadow = (high - np.maximum(open_p, close)) - (np.minimum(open_p, close) - low)
    vol_adj_shadow = shadow / range_

    # 3. Price-Volume Interaction: Pressure signal
    # Identify institutional accumulation/distribution via volume-price correlation
    price_pressure = CORR(close, volume, 20)

    # 4. Residualization: Isolate idiosyncratic component using REGBETA
    # Remove market beta to ensure signal target is stock-specific performance
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 5. Composite Alpha Construction with Non-linear interaction
    # Combine price pressure and shadow signals into a multiplicative core
    # gated by macro bias to improve responsiveness to regime shifts
    core_alpha = vol_adj_shadow * price_pressure * macro_bias
    raw_signal = core_alpha * resid_ret.rolling(20).mean()

    # 6. Temporal Smoothing: Apply decay to manage turnover
    # 25-bar window balances decay horizon and signal persistence
    smoothed = DECAYLINEAR(raw_signal, 25)

    # Final cross-sectional ranking ensures Gaussian-like output distribution
    return ZSCORE(RANK(smoothed))