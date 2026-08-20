from __future__ import annotations
import pandas as pd
from helper import EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant series to cross-sectional space
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure signal: VWAP-to-Close divergence
    # Indicates potential price pressure or institutional flow
    price_pressure = (vwap / close) - 1.0

    # 2. Volatility normalization using Parkinson range
    # High volatility names are often lottery stocks; dampen their signal
    # Range is high/low to capture intraday volatility
    parkinson_vol = (high / low).rolling(20).mean()

    # 3. Residualizing momentum signal
    # Isolate idiosyncratic return by removing market beta exposure
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    momentum = resi_ret.rolling(20).sum()

    # 4. Combining signals and applying volatility filter
    # Interaction of price pressure and momentum, adjusted by inverse volatility
    raw_signal = (price_pressure + momentum) / (parkinson_vol + 1e-9)

    # 5. EMA smoothing to reduce turnover and increase persistence
    # 30-bar window provides stability while maintaining responsiveness
    smoothed_factor = EMA(raw_signal, 30)

    # Final cross-sectional ranking to ensure robust tail performance
    return ZSCORE(smoothed_factor)