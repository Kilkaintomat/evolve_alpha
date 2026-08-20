from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, CORR, TS_STD, TS_RANK, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for vectorized cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Residual return beta-neutralization
    # Captured for beta-neutral construction
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 2. Intraday price pressure: Reversal component
    price_pressure = (close / (vwap + 1e-9)) - 1.0

    # 3. Path-quality filter using rolling volatility rank
    # Avoids high-volatility, low-conviction regimes to improve consistency
    std_20 = TS_STD(ret, 20)
    path_quality = 1.0 - TS_RANK(std_20, 60)

    # 4. Volatility-regime gate using Parkinson range
    # Adaptive risk adjustment for market stress
    parkinson_vol = ((np.log(high) - np.log(low))**2).rolling(20).mean()
    vol_gate = 1.0 / (1.0 + parkinson_vol)

    # 5. Liquidity-adjusted volume conviction
    # Captures microstructure friction
    conviction = CORR(residual_ret, volume, 60)

    # 6. Hybrid Alpha Signal
    # Combining price reversal, liquidity conviction, and path filters
    raw_signal = ZSCORE(price_pressure) * ZSCORE(conviction) * path_quality * vol_gate

    # 7. EMA smoothing to balance turnover and signal persistence
    # 25-day span targets improved turnover_reg without excessive lag
    smoothed_signal = EMA(raw_signal, 25)

    return RANK(smoothed_signal)